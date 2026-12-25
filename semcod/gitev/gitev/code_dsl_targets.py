"""Turn Code DSL symbol candidates into slice targets that a pinned commit confirms.

A Code DSL document says what a language server reported. This module reads the named commit from Git and keeps
only functions that are really there. It runs no repository code and no model. Conformance of the document, a
confirmed symbol and a passed code test are three different results, and the report never merges them.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

from .fingerprints import digest_bytes, digest_json_strict
from .slm.slices import first_line, functions

SCHEMA = "gitev.code-dsl-targets/v1"
DOCUMENT_SCHEMA = "wellmanifest.code/json/v1"
_SHA40 = re.compile(r"[0-9a-f]{40}")
_OPERATIONS = ("document_symbols", "workspace_symbols")
_MALFORMED = (KeyError, TypeError, AttributeError)


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True, timeout=30).stdout


class _Commit:
    """Files of one commit. ``files`` keeps parsed files, so a second pass measures the warm time."""

    def __init__(self, root, revision):
        self.root, self.revision, self.files = root, revision, {}

    def load(self, path):
        if path not in self.files:
            # A symbolic link, a submodule and a folder have other modes.
            mode = _git(self.root, "ls-tree", "--full-tree", self.revision, "--", path).split(b" ", 1)[0]
            if mode not in (b"100644", b"100755"):
                raise ValueError("not_in_commit")
            data = _git(self.root, "cat-file", "blob", f"{self.revision}:{path}")
            try:
                self.files[path] = (data, list(functions(ast.parse(data))))
            except (SyntaxError, ValueError, RecursionError):
                raise ValueError("not_parsable") from None
        return self.files[path]


def _relative(uri, root_uri):
    prefix = root_uri.rstrip("/") + "/"
    path = uri.removeprefix(prefix)
    if (not uri.startswith(prefix) or not re.fullmatch(r"[\w][\w ./-]*", path)
            or any(part.startswith((".", "-")) or not part for part in path.split("/"))):
        raise ValueError("outside_workspace")
    return path


def _names(qualified, path):
    """The server may put the module before the name, in full or without its leading folders."""
    parts = path.removesuffix(".py").removesuffix("/__init__").split("/")
    modules = [".".join(parts[index:]) + "." for index in range(len(parts))]
    return {qualified, *(qualified.removeprefix(module) for module in modules)}


def _confirm(commit, symbol, workspace, snapshot):
    subject, location = snapshot["subject"], symbol["location"]
    if subject["workspaceRevision"] != commit.revision or subject["dirty"] is not False or snapshot["stale"] is not False:
        raise ValueError("snapshot_not_pinned")
    if symbol["language"] != "python":
        raise ValueError("unsupported_language")
    path = _relative(location["artifactUri"], workspace["rootUri"])
    data, found = commit.load(path)
    digest = digest_bytes(data)
    reported = [doc["digest"] for doc in subject["documents"] if doc["artifactUri"] == location["artifactUri"]]
    if reported != [f"sha256:{digest}"]:
        raise ValueError("digest_mismatch")
    names = _names(symbol["qualifiedName"], path)
    matches = [(name, node) for name, node in found if name in names]
    if not matches:
        raise ValueError("symbol_not_found")
    if len(matches) > 1:
        raise ValueError("ambiguous_symbol")
    name, node = matches[0]
    first = first_line(node)
    if not first <= location["range"]["start"]["line"] + 1 <= node.lineno:  # Code DSL counts lines from 0.
        raise ValueError("line_mismatch")
    return {"file": path, "symbol": name, "first": first, "last": node.end_lineno, "file_sha256": digest,
            "target": f"gitev://source/{quote(path)}?sha256={digest}#L{first}-L{node.end_lineno}"}


def _pass(commit, candidates):
    confirmed, rejected = {}, []
    for candidate in candidates:
        symbol = candidate[0]
        try:
            row = _confirm(commit, *candidate)
            confirmed[row["target"]] = row
        except _MALFORMED:
            rejected.append({"symbol": symbol.get("qualifiedName") if isinstance(symbol, dict) else None, "reason": "malformed"})
        except ValueError as exc:
            rejected.append({"symbol": symbol["qualifiedName"], "reason": str(exc)})
    return list(confirmed.values()), rejected


def _candidates(document_set):
    documents = document_set["documents"]
    workspaces = {doc["workspaceId"]: doc for doc in documents if doc["kind"] == "workspace"}
    return [(symbol, workspaces[doc["workspaceId"]], doc) for doc in documents
            if doc["kind"] == "snapshot" and doc["operation"] in _OPERATIONS for symbol in doc["results"]["symbols"]]


def confirm_symbols(document_set, root, revision, *, validate=None):
    """Return targets for ``gitev.slm.plan`` that exist in commit ``revision`` of the repository ``root``.

    Each target has the digest of its file, so the plan refuses a checkout with other content. ``validate`` is the
    check of the Code DSL standard and returns a list of findings. Without it the conformance is NOT_RUN. A document
    with findings gives no targets.
    """
    if not isinstance(revision, str) or not _SHA40.fullmatch(revision):
        raise ValueError("revision must be a full commit SHA")
    if not isinstance(document_set, dict) or document_set.get("schema") != DOCUMENT_SCHEMA:
        raise ValueError("expected a Code DSL v1 document set")
    if _git(root, "cat-file", "-t", revision).strip() != b"commit":
        raise ValueError("revision is not a commit")
    findings = None if validate is None else list(validate(json.loads(json.dumps(document_set))))
    confirmed, rejected, timing = [], [], {"cold_ms": None, "warm_ms": None}
    if not findings:
        try:
            candidates = _candidates(document_set)
        except _MALFORMED:
            raise ValueError("malformed Code DSL document set") from None
        commit = _Commit(root, revision)
        marks = [time.perf_counter()]
        for _ in timing:
            confirmed, rejected = _pass(commit, candidates)
            marks.append(time.perf_counter())
        timing = {name: round((marks[i + 1] - marks[i]) * 1000, 3) for i, name in enumerate(timing)}
    return {
        "schema": SCHEMA,
        "revision": revision,
        "document_sha256": digest_json_strict(document_set),
        "conformance": {"status": "NOT_RUN" if findings is None else "FAILED" if findings else "PASSED",
                        "findings": len(findings or [])},
        "confirmed": confirmed,
        "rejected": rejected,
        "code_test": {"status": "NOT_RUN"},
        "timing": timing,
        "execution_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args(argv)
    try:
        report = confirm_symbols(json.loads(args.document.read_bytes()), args.root, args.revision)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["confirmed"] and not report["rejected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
