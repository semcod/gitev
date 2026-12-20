"""Dispatch verified SLM requests to a local Ollama chat endpoint and keep a replayable receipt.

Every request is rechecked with ``verified_request`` (plan pin, input hashes, prompt)
right before dispatch. Only complete replies (``done_reason == "stop"``) are written,
exclusively, as ``<job-id>.txt``. Existing replies are kept, so a second run with a
stronger model over the same directory fills only the missing jobs (escalation).
The receipt records the model digest, options and SHA-256 of every answer; it grants
no authority and never contains the prompt or answer text.
"""
import ast
import hashlib
import json
import os
import symtable
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .. import oqllm
from ..fingerprints import digest_json_strict
from .plan import read
from .preview import _messages, _normalize, _verified_inputs, replace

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


def _localize_imports(job, text):
    """Recover a plain function reply with stray, referenced stdlib imports.

    Moving an import changes binding and evaluation time. Restrict recovery to
    simple function scopes, and leave the result subject to preview and tests.
    """
    if job["mode"] != "function" or job.get("extract") or "." in job["symbol"]:
        return None
    code, notes = _normalize(text.replace("\r\n", "\n").rstrip("\n"), job, "")
    tree = ast.parse(code)
    if len(tree.body) < 2 or not isinstance(tree.body[-1], ast.FunctionDef):
        return None
    *imports, fn = tree.body
    if fn.name != job["symbol"] or fn.decorator_list or fn.args.defaults or any(fn.args.kw_defaults):
        return None
    if not all(isinstance(node, ast.Import) for node in imports):
        return None
    aliases = [alias for node in imports for alias in node.names]
    if not all(alias.name in sys.stdlib_module_names for alias in aliases):
        return None
    names = [alias.asname or alias.name for alias in aliases]
    if len(set(names)) != len(names) or fn.name in names:
        return None
    header = (fn.args, fn.returns)
    if any(isinstance(node, ast.Name) and node.id in names
           for part in header if part is not None for node in ast.walk(part)):
        return None
    scope, = symtable.symtable(code, "<reply>", "exec").get_children()
    if scope.get_children() or any(isinstance(node, (ast.Global, ast.Nonlocal)) for node in ast.walk(fn)):
        return None
    if any(isinstance(node, ast.Name) and node.id in {"locals", "globals", "vars", "dir", "eval", "exec", "__import__"}
           for node in ast.walk(fn)):
        return None
    if not all(name in scope.get_identifiers() and scope.lookup(name).is_global()
               and scope.lookup(name).is_referenced() for name in names):
        return None
    index = int(ast.get_docstring(fn, clean=False) is not None)
    fn.body[index:index] = imports
    return ast.unparse(fn) + "\n", [*notes, "local-import-relocated"]


def _verified_reply(source, job, text):
    try:
        return text, _verify(source, job, text)
    except (SyntaxError, ValueError) as original:
        try:
            recovered = _localize_imports(job, text)
            if recovered is not None:
                candidate, notes = recovered
                return candidate, [*notes, *_verify(source, job, candidate)]
        except (SyntaxError, ValueError):
            pass
        raise original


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
                candidate, attempt["warnings"] = _verified_reply(source, job, text)
            except (SyntaxError, ValueError) as err:
                attempt.update(status="rejected", error=str(err).replace(job["urn"] + ": ", "")[:300])
                rejected = replies / "rejected"
                rejected.mkdir(mode=0o700, exist_ok=True)
                _write(rejected / f"{job['id']}.{len(attempts)}.txt", text)
                continue
            if candidate != text:
                originals = replies / "normalized"
                originals.mkdir(mode=0o700, exist_ok=True)
                original_path = originals / f"{job['id']}.{attempt['answer_sha256']}.txt"
                try:
                    _write(original_path, text)
                except FileExistsError:
                    if original_path.is_symlink() or original_path.read_bytes() != text.encode():
                        raise
                attempt["written_sha256"] = hashlib.sha256(candidate.encode()).hexdigest()
            _write(dest, candidate)
            attempt["status"] = "written"
            break
        last = attempts[-1]
        records.append({**record, "status": last["status"], "model": last["model"], "attempts": attempts,
                        **{k: last[k] for k in ("stop", "ms", "input", "output", "answer_sha256", "written_sha256", "error", "warnings")
                           if k in last}})
    return {"schema": "gitev.slm.run/v1", "pin": pin, "model": model, "model_digest": digests[model],
            "models": digests, "url": base, "options": options, "jobs": records,
            "publication_authorized": False}
