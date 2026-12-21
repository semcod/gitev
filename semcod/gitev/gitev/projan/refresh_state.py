"""One refresh per call. Private local state is advisory, never a dispatch queue."""
from __future__ import annotations

import ast
import fcntl
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from ..fingerprints import digest_bytes, digest_json_strict
from ..slm.plan import read
from .triage import triage

_LIMIT = 16_000_000


def _load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > _LIMIT:
        raise ValueError("invalid or oversized observation")
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or not data:
        raise ValueError("invalid observation")
    return data


def _tool(path, root):
    path = Path(path)
    if (not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK)
            or path.resolve().is_relative_to(root) or path.is_relative_to(root)):
        raise ValueError("expected an absolute, trusted executable outside the analyzed project")
    return path


def analyze(root, *, state, python, ruff, cached, preview=None):
    interpreter = _tool(python, root)
    with tempfile.TemporaryDirectory(dir=state) as work:
        env = {"HOME": work, "TMPDIR": work, "XDG_CACHE_HOME": work, "LANG": "C.UTF-8",
               "RUFF_CACHE_DIR": work + "/ruff-cache", "RAYON_NUM_THREADS": "1", "PATH": work + "/no-tools"}
        if ruff is not None:
            binary = _tool(ruff, root)
            if binary.name != "ruff" or os.pathsep in work:
                raise ValueError("expected the path to ruff")
            tools = Path(work) / "tools"
            tools.mkdir()
            (tools / "ruff").symlink_to(binary)
            env["PATH"] = str(tools)
        # Isolate imports from the analyzed tree, Python startup variables and user site.
        cmd = [interpreter, "-IB", Path(__file__).with_name("_providers.py"), root, cached]
        if preview is not None:
            filename, expected, data = preview
            (Path(work) / "candidate.py").write_bytes(data)
            cmd.extend((filename, expected))
        try:
            completed = subprocess.run(cmd, check=False, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Projan analysis timed out") from exc
        if completed.returncode:
            error = Path(work) / "failure.json"
            reason = _load(error)["reason"] if error.is_file() else "check tool versions and project scope"
            raise ValueError(f"incomplete Projan analysis: {reason}")
        return _load(Path(work) / "observation.json")


@contextmanager
def locked(project, state):
    root, state = Path(project), Path(state)
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("use a canonical absolute project directory")
    if state.resolve() != state or state.is_relative_to(root) or root.is_relative_to(state):
        raise ValueError("use a separate absolute state directory outside the project")
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError("private state directory required (0700)")
    fd = os.open(state, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("refresh already in progress") from exc
        yield root, state
    finally:
        os.close(fd)


def _functions(root, name, rows, observation):
    path = Path(name)
    if (not name.endswith(".py") or {"test", "tests"} & set(path.parts)
            or path.name.startswith("test_") or path.name.endswith("_test.py")):
        return
    data = read(root, name)
    sha = digest_bytes(data)
    lines = data.splitlines(keepends=True)
    nodes = [n for n in ast.parse(data).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    counts = Counter(n.name for n in nodes)
    by_line = {n.lineno: n for n in nodes}
    for row in rows:
        if row["file_sha256"] != sha:
            raise ValueError("source changed after analysis")
        node = by_line.get(row["line"])
        if (not isinstance(node, ast.FunctionDef) or node.name != row["symbol"] or counts[node.name] != 1
                or node.decorator_list or any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in ast.walk(node))):
            continue
        first, last = node.lineno, node.end_lineno
        # These signals are supporting evidence. Shared code or style alone
        # does not authorize rewriting a function or merging two APIs.
        rules = Counter(rule for rule, line in observation.get("issues", {}).get(name, [])
                        if first <= line <= last)
        groups = [g["group"] for g in observation["metrics"].get("redup", {}).get("groups", [])
                  if [name, first, last, node.name] in g["members"]]
        yield {**row, "id": digest_json_strict([name, node.name]), "last": last,
               "source_sha256": digest_bytes(b"".join(lines[first - 1:last])),
               "prefact": dict(rules), "duplicates": sorted(groups)}


def _candidates(root, observation, overlay=None):
    by_file = {}
    for row in observation["targets"]:
        by_file.setdefault(row["file"], []).append(row)
    result = []
    for name, rows in by_file.items():
        directory = overlay[1] if overlay and overlay[0] == name else root
        result.extend(_functions(directory, name, rows, observation))
    if len({r["id"] for r in result}) != len(result):
        raise ValueError("ambiguous analysis targets")
    return sorted(result, key=lambda x: (-x["cc"], -len(x["duplicates"]), x["file"], x["symbol"]))


def _delta(old, new):
    def measure(row):
        return {k: v for k, v in row.items() if k not in ("line", "last", "file_sha256")}

    before = {x["id"]: x for x in old}
    now = {x["id"]: x for x in new}
    same = now.keys() & before.keys()
    return {"added": sorted(now.keys() - before.keys()), "retired": sorted(before.keys() - now.keys()),
            "updated": sorted(k for k in same if measure(before[k]) != measure(now[k])),
            "moved": sorted(k for k in same if before[k]["line"] != now[k]["line"])}


def _save(path, record):
    body = json.dumps({"data": record, "sha256": digest_json_strict(record)}, allow_nan=False).encode()
    if len(body) > _LIMIT:
        raise ValueError("oversized observation")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        pending = Path(tmp) / "current.json"
        pending.write_bytes(body)
        os.replace(pending, path)


def _previous(path: Path, project_id: str) -> dict:
    if not path.exists() and not path.is_symlink():
        return {}
    saved = _load(path)
    old = saved.get("data")
    if (not isinstance(old, dict) or old.get("project") != project_id
            or digest_json_strict(old) != saved.get("sha256")):
        raise ValueError("corrupt state or wrong project")
    return old


def update(root, state, python, ruff, force, tests=None, *, persist=True):
    path = state / "current.json"
    project_id = digest_bytes(os.fsencode(root))
    old = _previous(path, project_id)
    cached = "" if force else old.get("snapshot", "")
    sample = analyze(root, state=state, python=python, ruff=ruff, cached=cached)
    hit = sample.get("unchanged") is True
    if hit:
        if not cached or sample["snapshot"] != cached:
            raise ValueError("invalid reuse")
        latest = old
    else:
        latest = {"project": project_id, "snapshot": sample["snapshot"], "providers": sample["providers"],
                  "metrics": sample["metrics"], "candidates": _candidates(root, sample)}
    delta = _delta(old.get("candidates", []), latest["candidates"])
    # Re-read tests on every event, including source cache hits. The plan
    # will bind its own explicit test set independently of this advisory view.
    matches = triage(root, latest["candidates"], tests) if tests is not None else None
    if persist and latest != old:
        _save(path, latest)
    # Willman versions predating GitEv-specific handling look at status.
    # An observation is never successful completion of a refactoring.
    pending = bool(latest["candidates"])
    return {**latest, "triage": matches, "schema": "gitev.projan/v1", "tool": "gitev", "stage": "needs_input",
            "status": "clarify" if pending else "no_work",
            "reason": "Select one function and its tests" if pending else "No eligible functions",
            "approval_required": True, "execution_authorized": False, "publication_authorized": False,
            "dispatched_count": 0, "cached": hit, "delta": delta}


def refresh(project, state, *, python=sys.executable, ruff=None, force=False, tests=None):
    """Measure live inputs or return the last complete identical observation."""
    with locked(project, state) as (root, directory):
        return update(root, directory, python, ruff, force, tests)
