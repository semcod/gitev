"""Static plan feasibility for explicitly provided tests. Never writes a bundle."""
from __future__ import annotations

import ast
from collections import Counter, defaultdict
from pathlib import Path

from ..fingerprints import digest_bytes, digest_json_strict
from ..slm.focus import _cases, focus, index_tests
from ..slm.plan import inputs
from ..slm.slices import requests
from ._providers import MAX_FILES

GOAL = "Simplify this function. Preserve behavior, return types, public signatures and side effects."
BYTE_LIMIT, LINE_LIMIT = 4096, 60
# Advisory matching uses the same inventory ceiling as Projan. The smaller
# selection limit remains in place for a single verified proposal.
MAX_TEST_FILES = MAX_FILES


def check_tests(tests, *, limit=100):
    if (not isinstance(tests, (list, tuple)) or not 1 <= len(tests) <= limit
            or not all(isinstance(t, str) and t.endswith(".py")
                       and (Path(t).name.startswith("test_") or Path(t).name.endswith("_test.py"))
                       for t in tests)):
        raise ValueError("supply explicit Python test paths")


def _imports(body):
    names = defaultdict(set)
    for node in body:
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                names[alias.asname or alias.name].add(f"{node.module}.{alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                head = alias.name.split(".")[0]
                names[alias.asname or head].add(alias.name if alias.asname else head)
    return names


def direct_calls(files):
    # slm.focus also matches unqualified names. Require an imported call in
    # a test body, so another project module with the same symbol cannot win.
    called = defaultdict(set)
    for path, data in files.items():
        tree = ast.parse(data)
        globals_ = _imports(tree.body)
        for node_id, case in _cases(path, tree):
            bindings = {**globals_, **_imports(case.body)}
            for n in ast.walk(case):
                if isinstance(n, ast.arg):
                    bindings.pop(n.arg, None)
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    bindings.pop(n.id, None)
            for call in (n for n in ast.walk(case) if isinstance(n, ast.Call)):
                first, dot, rest = ast.unparse(call.func).partition(".")
                imports = bindings.get(first, set())
                if len(imports) == 1:
                    called[next(iter(imports)) + dot + rest].add(node_id)
    return called


def matching_units(item, units, calls):
    parts = Path(item["file"]).with_suffix("").parts
    if parts[-1] == "__init__":
        parts = parts[:-1]
    modules = [parts, parts[1:]] if parts and parts[0] == "src" else [parts]
    hits = set()
    for module in modules:
        hits.update(calls.get(".".join((*module, item["symbol"])), ()))
    return sorted(hits.intersection(units))


def _match(row, data, index, calls):
    first, last = row["line"], row["last"]
    if last - first >= LINE_LIMIT:
        return "needs_split", []
    target = first, last, row["file_sha256"], GOAL
    try:
        job, _ = next(requests(row["file"], data, [target], BYTE_LIMIT, LINE_LIMIT, {}, None))
    except (ValueError, StopIteration):
        return "unsupported_slice", []
    if job["mode"] != "function" or (job["first"], job["last"]) != (first, last):
        return "needs_split", []
    unit = matching_units(row, focus(job, index, {}, data)["unit"], calls)
    return ("test_match" if unit else "missing_test"), unit


def triage(root, candidates, tests):
    check_tests(tests, limit=MAX_TEST_FILES)
    # One global index deduplicates test nodes across the whole observation.
    # inputs() still enforces the shared 32 MB bound and per-file constraints.
    data = inputs(root, set(tests) | {c["file"] for c in candidates})
    hashes = {path: digest_bytes(content) for path, content in data.items()}
    test_data = {t: data[t] for t in tests}
    index, _ = index_tests(test_data)
    calls = direct_calls(test_data)
    rows = []
    for item in candidates:
        path = item["file"]
        if hashes[path] != item["file_sha256"]:
            raise ValueError("source changed during test matching")
        status, unit = _match(item, data[path], index, calls)
        rows.append({"id": item["id"], "symbol": item["symbol"], "file": path, "status": status,
                     "test_count": len(unit), "test_examples": unit[:5]})
    return {"evidence": "static_only", "tests_sha256": digest_json_strict({t: hashes[t] for t in tests}),
            "counts": dict(Counter(r["status"] for r in rows)), "rows": rows}
