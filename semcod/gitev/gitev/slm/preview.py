"""Compose verified replacements in fresh directories. Never write into source files."""
import ast
import json
from collections import defaultdict
from pathlib import Path

from ..fingerprints import digest_bytes, digest_json_strict
from .focus import commands
from .plan import encoded, inputs, read, write
from .slices import FUNCTIONS, first_line, functions


def _insert(tree, job, code):
    """Edit a reference AST. The reparsed source must match it exactly."""
    left, right = job["first"], job["last"]
    fn = next(node for name, node in functions(tree) if name == job["symbol"]
              and first_line(node) <= left and node.end_lineno >= right)
    if job["mode"] == "function":
        if fn.col_offset:
            wrapper = ast.parse("class Owner:\n" + code).body
            if len(wrapper) != 1:
                raise ValueError("escaped class")
            nodes = wrapper[0].body
        else:
            nodes = ast.parse(code).body
        if len(nodes) != 1 or not isinstance(nodes[0], FUNCTIONS):
            raise ValueError("expected one function")
        old, new = fn.body, nodes[0].body
        nodes[0].body = old
        if ast.dump(nodes[0]) != ast.dump(fn):
            raise ValueError("function contract changed")
        fn.body = new
    else:
        wrapper = ast.parse("def scope():\n" + code).body
        if len(wrapper) != 1:
            raise ValueError("escaped function")
        start = next(i for i, stmt in enumerate(fn.body) if first_line(stmt) == left)
        end = next(i for i, stmt in enumerate(fn.body) if stmt.end_lineno == right)
        fn.body[start:end + 1] = wrapper[0].body


def replace(data, edits):
    text = data.decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    if newline == "\r\n" and "\n" in text.replace("\r\n", ""):
        raise ValueError("mixed newlines")
    lines = text.split(newline)
    tree = ast.parse(text)
    for job, answer in reversed(edits):
        if answer.strip() == "KEEP":
            continue
        code = answer.replace("\r\n", "\n").rstrip("\n")
        if not code.strip() or "\r" in code:
            raise ValueError("invalid replacement")
        _insert(tree, job, code)
        lines[job["first"] - 1:job["last"]] = code.split("\n")
    result = newline.join(lines).encode()
    compile(result, "<preview>", "exec")
    if ast.dump(ast.parse(result)) != ast.dump(tree):
        raise ValueError("edit crossed its AST boundary")
    return result


def _verified_inputs(root, bundle, pin, only):
    manifest = json.loads(read(bundle, "plan.json"))
    if digest_json_strict(manifest) != pin or manifest["schema"] != "gitev.slm/v1":
        raise ValueError("manifest pin mismatch")
    source = inputs(root, manifest["inputs"])
    if any(digest_bytes(data) != manifest["inputs"][path] for path, data in source.items()):
        raise ValueError("source, support or test drift")
    jobs = [job for job in manifest["jobs"] if only is None or job["urn"] == only]
    if not jobs:
        raise ValueError("unknown slice")
    return manifest, source, jobs


def _messages(bundle, job):
    key = job["id"]
    messages = json.loads(read(bundle, f"jobs/{key}/messages.json", 65536))
    if digest_json_strict([job["uri"], messages]) != key:
        raise ValueError("prompt drift")
    return messages


def verified_request(root, bundle, pin, urn):
    """Recheck the dispatcher pin, input hashes and prompt before a single dispatch."""
    if not isinstance(urn, str) or not urn:
        raise ValueError("expected one slice URN")
    _, _, (job,) = _verified_inputs(root, bundle, pin, urn)
    return job, _messages(bundle, job)


def preview(root, bundle, pin, replies, out, *, only=None):
    """Only trusted dispatcher arguments name files. A reply is replacement text."""
    manifest, source, jobs = _verified_inputs(root, bundle, pin, only)
    edits = defaultdict(list)
    paths = set(manifest["support"])
    for job in jobs:
        key = job["id"]
        _messages(bundle, job)
        reply = read(replies, key + ".txt", 8192).decode("utf-8")
        edits[job["path"]].append((job, reply))
        for kind in ("unit", "e2e"):
            paths.update(node.split("::")[0] for node in job["tests"][kind])
    updates = {name: replace(source[name], changes) for name, changes in edits.items()}
    checks = commands(jobs)
    result = {"pin": pin, "slices": [job["urn"] for job in jobs],
              "changed": [name for name in updates if updates[name] != source[name]], **checks}
    out = Path(out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in sorted(paths | updates.keys()):
        write(out, f"baseline/{name}", source[name])
        write(out, f"candidate/{name}", updates.get(name, source[name]))
    write(out, "checks.json", encoded(result))
    return result
