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

from .. import oqllm
from ..fingerprints import digest_json_strict
from .plan import read
from .preview import _messages, _verified_inputs, replace

DEFAULT_URL = oqllm.ORIGIN
DEFAULT_MODEL = "qwen3.5:4b"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096}


def _endpoint(url):
    return oqllm.normalize_origin(url)


def _json(opener, url, payload=None, timeout=30, headers=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, headers=headers or {"Content-Type": "application/json"})
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)


MAX_ANSWER = 256 * 1024


def _chat(opener, url, payload, timeout):
    """Ask a local Ollama stream or the api.oqllm.com chat gateway and return one final chunk."""
    if oqllm.is_cloud(url):
        options = payload.get("options") or {}
        reply = oqllm.chat_json(
            url, payload["model"], payload["messages"], timeout=timeout, opener=opener,
            max_tokens=options.get("num_predict", 1024), temperature=options.get("temperature", 0),
            seed=options.get("seed"), reasoning_effort="none",
        )
        return {"model": reply["model"], "done": True, "done_reason": reply["stop"],
                "message": {"role": "assistant", "content": reply["content"]},
                "prompt_eval_count": reply.get("input"), "eval_count": reply.get("output")}
    request = urllib.request.Request(url + "/api/chat", data=json.dumps({**payload, "stream": True}).encode(),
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
    if oqllm.is_cloud(base):
        data = _json(opener, base + "/v1/models/", timeout=10, headers=oqllm.headers(base))
        for entry in data.get("data", []):
            if entry.get("id") == model:
                return entry.get("digest")
        raise ValueError(f"model {model} is not available at {base}")
    for entry in _json(opener, base + "/api/tags", timeout=10).get("models", []):
        if model in (entry.get("name"), entry.get("model")):
            return entry.get("digest")
    raise ValueError(f"model {model} is not available at {base}")


def _write(path, text):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        out.write(text)


def _verify(source, job, text):
    """Apply the reply in memory with the preview checks. Nothing is executed."""
    warnings = []
    replace(source[job["path"]], [(job, text)], warnings=warnings)
    return [w["code"] for w in warnings]


def run(root, bundle, pin, replies, *, model=DEFAULT_MODEL, url=DEFAULT_URL, num_predict=1024,
        timeout=300, only=None, opener=None, escalate=()):
    """Ask the models in order for every job without a reply and write the first reply that
    passes the preview checks. Return the run receipt."""
    if not 1 <= num_predict <= 8192 or not 1 <= timeout <= 3600:
        raise ValueError("invalid generation budget")
    models = [model, *escalate]
    if len(set(models)) != len(models) or len(models) > 4:
        raise ValueError("expected up to four distinct models")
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
    digests = {name: _digest(opener, base, name) for name in models}
    options = {**OPTIONS, "num_predict": num_predict}
    records = []
    for job in jobs:
        record = {"id": job["id"], "urn": job["urn"], "symbol": job["symbol"]}
        dest = replies / f"{job['id']}.txt"
        if dest.exists() or dest.is_symlink():
            records.append({**record, "status": "kept"})
            continue
        # Recheck pin, inputs and prompt right before dispatch.
        _, source, (job,) = _verified_inputs(root, bundle, pin, job["urn"])
        messages = _messages(bundle, job)
        attempts = []
        for name in models:
            attempt = {"model": name}
            attempts.append(attempt)
            payload = {"model": name, "messages": messages, "stream": True, "think": False, "options": options}
            started = time.monotonic()
            try:
                answer = _chat(opener, base, payload, timeout)
            except (OSError, ValueError) as err:
                if isinstance(err, oqllm.ModelMismatchError):
                    raise
                # One failed request must not discard the receipt for the others.
                attempt.update(status="error", error=f"{type(err).__name__}: {err}"[:300],
                               ms=round((time.monotonic() - started) * 1000))
                continue
            if answer.get("model") != name or answer.get("done") is not True:
                raise ValueError(f"{job['urn']}: unexpected response from the model endpoint")
            text = answer["message"]["content"]
            stop = answer.get("done_reason")
            attempt.update(stop=stop, ms=round((time.monotonic() - started) * 1000),
                           input=answer.get("prompt_eval_count"), output=answer.get("eval_count"),
                           answer_sha256=hashlib.sha256(text.encode()).hexdigest())
            if stop != "stop":
                attempt["status"] = "incomplete"
                continue
            try:
                attempt["warnings"] = _verify(source, job, text)
            except (SyntaxError, ValueError) as err:
                attempt.update(status="rejected", error=str(err).replace(job["urn"] + ": ", "")[:300])
                rejected = replies / "rejected"
                rejected.mkdir(mode=0o700, exist_ok=True)
                _write(rejected / f"{job['id']}.{len(attempts)}.txt", text)
                continue
            _write(dest, text)
            attempt["status"] = "written"
            break
        last = attempts[-1]
        records.append({**record, "status": last["status"], "model": last["model"], "attempts": attempts,
                        **{k: last[k] for k in ("stop", "ms", "input", "output", "answer_sha256", "error", "warnings")
                           if k in last}})
    return {"schema": "gitev.slm.run/v1", "pin": pin, "model": model, "model_digest": digests[model],
            "models": digests, "url": base, "options": options, "jobs": records,
            "publication_authorized": False}
