"""Dispatch verified SLM requests to a local Ollama chat endpoint and keep a replayable receipt.

Every request is rechecked with ``verified_request`` (plan pin, input hashes, prompt)
right before dispatch. Only complete replies (``done_reason == "stop"``) are written,
exclusively, as ``<job-id>.txt``. Existing replies are kept, so a second run with a
stronger model over the same directory fills only the missing jobs (escalation).
The receipt records the model digest, options and SHA-256 of every answer; it grants
no authority and never contains the prompt or answer text.
"""
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

from ..fingerprints import digest_json_strict
from .plan import read
from .preview import verified_request

DEFAULT_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen3.5:4b"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096}


def _endpoint(url):
    parts = urllib.parse.urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username
            or parts.password or parts.query or parts.fragment or parts.path not in ("", "/")):
        raise ValueError("expected a plain http(s) Ollama base URL")
    return f"{parts.scheme}://{parts.netloc}"


def _json(opener, url, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)


MAX_ANSWER = 256 * 1024


def _chat(opener, url, payload, timeout):
    """Stream NDJSON chunks. The timeout bounds each read, so a gateway that limits whole
    responses cannot cut a slow but progressing answer. Returns the final chunk with the
    assembled message text."""
    request = urllib.request.Request(url, data=json.dumps({**payload, "stream": True}).encode(),
                                     headers={"Content-Type": "application/json"})
    parts, size, final = [], 0, None
    with opener.open(request, timeout=timeout) as response:
        for line in response:
            if not line.strip():
                continue
            chunk = json.loads(line)
            if "error" in chunk:
                raise ValueError(f"model endpoint error: {chunk['error']}")
            text = chunk.get("message", {}).get("content", "")
            size += len(text.encode())
            if size > MAX_ANSWER:
                raise ValueError("answer exceeds the size limit")
            parts.append(text)
            if chunk.get("done"):
                final = chunk
                break
    if final is None:
        raise ValueError("stream ended before the final chunk")
    return {**final, "message": {"role": "assistant", "content": "".join(parts)}}


def _digest(opener, base, model):
    for entry in _json(opener, base + "/api/tags", timeout=10).get("models", []):
        if model in (entry.get("name"), entry.get("model")):
            return entry.get("digest")
    raise ValueError(f"model {model} is not available at {base}")


def _write(path, text):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        out.write(text)


def run(root, bundle, pin, replies, *, model=DEFAULT_MODEL, url=DEFAULT_URL, num_predict=1024,
        timeout=300, only=None, opener=None):
    """Ask the model for every job without a reply. Return the run receipt."""
    if not 1 <= num_predict <= 8192 or not 1 <= timeout <= 3600:
        raise ValueError("invalid generation budget")
    base = _endpoint(url)
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
    manifest = json.loads(read(bundle, "plan.json"))
    if digest_json_strict(manifest) != pin:
        raise ValueError("manifest pin mismatch")
    jobs = [job for job in manifest["jobs"] if only is None or job["urn"] == only]
    if not jobs:
        raise ValueError("unknown slice")
    replies = Path(replies)
    replies.mkdir(mode=0o700, parents=True, exist_ok=True)
    digest = _digest(opener, base, model)
    options = {**OPTIONS, "num_predict": num_predict}
    records = []
    for job in jobs:
        record = {"id": job["id"], "urn": job["urn"], "symbol": job["symbol"]}
        dest = replies / f"{job['id']}.txt"
        if dest.exists() or dest.is_symlink():
            records.append({**record, "status": "kept"})
            continue
        _, messages = verified_request(root, bundle, pin, job["urn"])
        payload = {"model": model, "messages": messages, "stream": True, "think": False, "options": options}
        started = time.monotonic()
        try:
            answer = _chat(opener, base + "/api/chat", payload, timeout)
        except (OSError, ValueError) as err:
            # One failed request must not discard the receipt for the others.
            records.append({**record, "status": "error", "error": f"{type(err).__name__}: {err}"[:300],
                            "ms": round((time.monotonic() - started) * 1000)})
            continue
        elapsed = round((time.monotonic() - started) * 1000)
        if answer.get("model") != model or answer.get("done") is not True:
            raise ValueError(f"{job['urn']}: unexpected response from the model endpoint")
        text = answer["message"]["content"]
        stop = answer.get("done_reason")
        if stop == "stop":
            _write(dest, text)
        records.append({**record, "status": "written" if stop == "stop" else "incomplete",
                        "stop": stop, "ms": elapsed, "input": answer.get("prompt_eval_count"),
                        "output": answer.get("eval_count"),
                        "answer_sha256": hashlib.sha256(text.encode()).hexdigest()})
    return {"schema": "gitev.slm.run/v1", "pin": pin, "model": model, "model_digest": digest,
            "url": base, "options": options, "jobs": records, "publication_authorized": False}
