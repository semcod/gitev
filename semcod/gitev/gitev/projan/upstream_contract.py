"""Adapter consuming projan.analysis-contract/v1 without TOON export (PLF-046).

Validates the read-only Projan library snapshot, preserves project-relative
paths even under .worktrees/ or .subactor/ ancestors (PLF-22346), and
normalizes shotgun_surgery findings deterministically (PLF-22347).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

PROJAN_CONTRACT_SCHEMA = "projan.analysis-contract/v1"
GITEV_SCAN_SCHEMA = "gitev.projan/v1"
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and _DIGEST_RE.fullmatch(value) is not None


def _is_relative_py_path(value: Any) -> bool:
    if not isinstance(value, str) or "\0" in value or not value.endswith(".py"):
        return False
    p = Path(value)
    return not p.is_absolute() and ".." not in p.parts and p.as_posix() == value


def validate_projan_contract(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Fail-closed validation of a projan.analysis-contract/v1 dictionary."""
    if not isinstance(payload, Mapping) or payload.get("schema") != PROJAN_CONTRACT_SCHEMA:
        raise ValueError("expected projan.analysis-contract/v1")
    if payload.get("code_executed") is not False:
        raise ValueError("projan contract must not execute analyzed code")
    scope = payload.get("scope")
    snapshot = payload.get("snapshot")
    provenance = payload.get("provenance")
    functions = payload.get("functions")
    if not isinstance(scope, Mapping) or not isinstance(snapshot, Mapping):
        raise ValueError("missing scope or snapshot")
    if not isinstance(provenance, Mapping) or provenance.get("mode") != "read_only":
        raise ValueError("expected read_only provenance")
    for key in ("config_sha256", "sources_sha256", "tests_sha256"):
        if not _is_digest(snapshot.get(key)):
            raise ValueError(f"invalid snapshot digest: {key}")
    if not isinstance(functions, list):
        raise ValueError("functions must be a list")

    normalized_functions: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for entry in functions:
        if not isinstance(entry, Mapping):
            raise ValueError("invalid function entry")
        fid = entry.get("id")
        rel_file = entry.get("file")
        symbol = entry.get("symbol")
        if not _is_digest(fid) or fid in seen_ids:
            raise ValueError("invalid or duplicate function id")
        if not _is_relative_py_path(rel_file):
            raise ValueError(f"invalid relative Python path: {rel_file!r}")
        if not isinstance(symbol, str) or not symbol.isidentifier():
            raise ValueError(f"invalid symbol: {symbol!r}")
        seen_ids.add(fid)
        normalized_functions.append({
            "id": fid,
            "file": rel_file,
            "line": int(entry.get("line", 1)),
            "symbol": symbol,
            "qualified_name": str(entry.get("qualified_name", f"{rel_file}::{symbol}")),
            "language": str(entry.get("language", "python")),
            "metrics": dict(entry.get("metrics") or {}),
        })
    normalized_functions.sort(key=lambda item: (item["file"], item["line"], item["id"]))
    return {
        "schema": PROJAN_CONTRACT_SCHEMA,
        "contract_version": str(payload.get("contract_version", "1.0.0")),
        "scope": dict(scope),
        "snapshot": dict(snapshot),
        "functions": normalized_functions,
        "metrics": dict(payload.get("metrics") or {}),
        "provenance": dict(provenance),
        "partial_errors": list(payload.get("partial_errors") or ()),
        "code_executed": False,
    }


def normalize_shotgun_smells(smells: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Deterministically normalize shotgun_surgery smells (PLF-22347 parity)."""
    normalized: list[dict[str, Any]] = []
    for smell in smells:
        if not isinstance(smell, Mapping):
            continue
        ctx = dict(smell.get("context") or {})
        affected = ctx.get("affected_functions")
        if isinstance(affected, (list, tuple, set)):
            ctx["affected_functions"] = sorted(str(fn) for fn in affected)
        normalized.append({
            "name": str(smell.get("name", "")),
            "type": str(smell.get("type", "")),
            "file": str(smell.get("file", "")),
            "line": int(smell.get("line", 0)),
            "context": ctx,
        })
    normalized.sort(key=lambda s: (s["type"], s["file"], s["line"], s["name"]))
    return normalized


def to_advisory_scan(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Convert a validated Projan contract into an advisory gitev.projan/v1 scan."""
    contract = validate_projan_contract(payload)
    root = str(contract["scope"].get("root", ""))
    project_hash = hashlib.sha256(root.encode("utf-8")).hexdigest()
    candidates = [
        {"id": fn["id"], "file": fn["file"], "symbol": fn["symbol"], "line": fn["line"]}
        for fn in contract["functions"]
        if fn["language"] == "python"
    ]
    return {
        "schema": GITEV_SCAN_SCHEMA,
        "tool": "gitev",
        "stage": "needs_input",
        "status": "clarify" if candidates else "no_work",
        "approval_required": True,
        "execution_authorized": False,
        "publication_authorized": False,
        "dispatched_count": 0,
        "project": project_hash,
        "snapshot": contract["snapshot"]["sources_sha256"],
        "tests_sha256": contract["snapshot"]["tests_sha256"],
        "candidates": candidates,
        "partial_errors": contract["partial_errors"],
        "toon_generated": False,
    }
