"""Bind one measured function to a GitEv bundle, with optional offline extraction."""
from __future__ import annotations

import ast
import json
import sys
import tempfile
from pathlib import Path

from ..fingerprints import digest_bytes, digest_json_strict
from ..slm import extract, plan, verified_request
from ..slm.plan import inputs, read
from ..slm.slices import address
from .assessment import assess
from .refresh_state import locked, update
from .triage import (
    BYTE_LIMIT,
    GOAL,
    LINE_LIMIT,
    check_tests,
    direct_calls,
    matching_units,
)


def _files(directory):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("invalid proposal directory")
    result = {}
    for path in directory.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError("invalid proposal artifact")
        if path.is_file():
            name = path.relative_to(directory).as_posix()
            result[name] = digest_bytes(read(directory, name))
    return result


def _check_extract(root, item):
    # Older GitEv installations can drop writes to captured variables or
    # partial updates when a context manager suppresses an exception.
    tree = ast.parse(read(root, item["file"]))
    fn = next((f for f in tree.body if isinstance(f, ast.FunctionDef) and f.lineno == item["line"]), None)
    if fn is None or fn.name != item["symbol"]:
        raise ValueError("function changed during extraction")
    complex_scopes = (ast.With, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef,
                      ast.Lambda, ast.GeneratorExp)
    if any(n is not fn and isinstance(n, complex_scopes) for n in ast.walk(fn)):
        raise ValueError("nested scopes and context managers require separate review")


def _build(root, item, tests, draft, extraction):
    path, first, last = item["file"], item["line"], item["last"]
    uri = address(path, item["file_sha256"], first, last)
    bundle = draft / "plan"
    receipt = plan(root, bundle, [(uri, GOAL)], tests=tests, byte_limit=BYTE_LIMIT, line_limit=LINE_LIMIT)
    manifest = json.loads(read(bundle, "plan.json"))
    if receipt["jobs"] != 1:
        raise ValueError("function needs a separate split plan")
    job, = manifest["jobs"]
    if (job["mode"] != "function" or job["path"] != path or job["symbol"] != item["symbol"]
            or (job["first"], job["last"]) != (first, last)):
        raise ValueError("expected one complete, matching function")
    focused = matching_units(item, job["tests"]["unit"], direct_calls(inputs(root, set(tests))))
    if not focused:
        raise ValueError("no focused unit test for this function")
    if extraction is not None:
        start, end, helper = extraction
        if (type(start) is not int or type(end) is not int or not first < start <= end <= last
                or not isinstance(helper, str) or not helper.isidentifier() or not helper.startswith("_")):
            raise ValueError("expected a private helper and statements inside the selected function")
        _check_extract(root, item)
        source = address(path, item["file_sha256"], start, end)
        extract(root, draft / "extraction", [(source, helper)])
    return receipt["pin"], job, focused


def prepare(project, state, *, target, snapshot, tests, extraction=None, python=sys.executable, ruff=None):
    """Prepare a pinned plan. No model, tests, queue mutations or target writes."""
    check_tests(tests)
    with locked(project, state) as (root, directory):
        # Never construct a proposal from a cached or caller-provided row.
        # Only a refresh should consume changes since the last observation.
        current = update(root, directory, python, ruff, force=True, persist=False)
        if current["snapshot"] != snapshot:
            raise ValueError("stale snapshot. Review the current candidates")
        item = next((row for row in current["candidates"] if row["id"] == target), None)
        if item is None:
            raise ValueError("unknown candidate")
        with tempfile.TemporaryDirectory(dir=directory) as work:
            draft = Path(work) / "draft"
            pin, job, focused = _build(root, item, tests, draft, extraction)
            assessment = None
            if extraction is not None:
                assessment = assess(root, directory, python, ruff, current, item,
                                    extraction[2], draft / "extraction/candidate")
                (draft / "assessment.json").write_text(json.dumps(assessment, sort_keys=True))
            verified_request(root, draft / "plan", pin, job["urn"])
            # Replay only an intact, byte-identical proposal. The plan pin also
            # binds test contents, even though tests are not production metrics.
            parent = directory / "proposals"
            if parent.is_symlink():
                raise ValueError("invalid proposal parent")
            parent.mkdir(mode=0o700, exist_ok=True)
            out = parent / digest_json_strict([snapshot, target, pin, extraction])
            reused = out.exists() or out.is_symlink()
            if reused:
                if _files(out) != _files(draft):
                    raise ValueError("proposal contents changed")
            else:
                draft.rename(out)
        return {"schema": "gitev.projan.proposal/v1", "tool": "gitev", "stage": "planned",
                "status": "clarify", "reason": "Review the proposal and run the full suite before approval",
                "snapshot": snapshot, "target": target, "pin": pin, "urn": job["urn"],
                "bundle": str(out / "plan"), "extraction": str(out / "extraction") if extraction else None,
                "focused_tests": focused, "test_evidence": "static_only",
                "assessment": assessment, "reused": reused, "full_suite_required": True, "approval_required": True,
                "execution_authorized": False, "publication_authorized": False, "dispatched_count": 0}
