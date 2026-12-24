"""Pinned snapshot evaluation separating symbol evidence from open gaps (GV-01)."""
from __future__ import annotations

import copy
import hashlib
import json
import re
from typing import Any

REPORT_SCHEMA = "semcod.gitev.pinned-snapshot-report/v1"
GAPS_SCHEMA = "semcod.gitev.snapshot-gaps/v1"
DEFAULT_SUPPORTED_LANGUAGES = frozenset({"python", "rust", "javascript", "typescript", "go", "php"})
_SHA40_RE = re.compile(r"^[a-f0-9]{40}$")
_DIGEST_RE = re.compile(r"^sha256:[a-f0-9]{64}$")


def _canonical_digest(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def evaluate_pinned_snapshot(
    snapshot: dict[str, Any],
    *,
    supported_languages: frozenset[str] = DEFAULT_SUPPORTED_LANGUAGES,
) -> dict[str, Any]:
    """Produce reproducible symbol evidence and a separate gap report for a pinned HEAD snapshot.

    Blocks automatic recommendation whenever HEAD is unpinned, the snapshot is stale,
    dependencies are incomplete, or any symbol/file uses an unsupported language.
    """
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot must be a dict")
    data = copy.deepcopy(snapshot)
    head_sha = data.get("head_sha")
    snapshot_digest = data.get("snapshot_digest")
    raw_scope = data.get("scan_scope", [])
    if not isinstance(raw_scope, list) or not all(isinstance(p, str) and p.strip() for p in raw_scope):
        raise ValueError("scan_scope must be a list of non-empty path strings")
    scan_scope = sorted(set(raw_scope))
    stale = bool(data.get("stale", False))
    missing_deps = sorted(set(data.get("missing_dependencies", [])))

    raw_symbols = data.get("symbols", [])
    if not isinstance(raw_symbols, list):
        raise ValueError("symbols must be a list")
    symbol_evidence = sorted(
        (
            {
                "symbol": str(sym["symbol"]),
                "file": str(sym["file"]),
                "line": int(sym["line"]),
                "language": str(sym["language"]).lower(),
                "evidence_sha256": str(sym["evidence_sha256"]),
            }
            for sym in raw_symbols
        ),
        key=lambda item: (item["file"], item["line"], item["symbol"]),
    )
    languages = sorted(
        {str(lang).lower() for lang in data.get("languages", [])}
        | {item["language"] for item in symbol_evidence}
    )
    unknown_languages = sorted(lang for lang in languages if lang not in supported_languages)

    blockers: list[str] = []
    gaps: list[dict[str, Any]] = []
    if not isinstance(head_sha, str) or _SHA40_RE.fullmatch(head_sha) is None:
        blockers.append("unpinned_head")
        gaps.append({"code": "GAP-UNPINNED-HEAD", "detail": "head_sha must be a 40-char lowercase commit SHA"})
    if not isinstance(snapshot_digest, str) or _DIGEST_RE.fullmatch(snapshot_digest) is None:
        blockers.append("unpinned_snapshot_digest")
        gaps.append({"code": "GAP-UNPINNED-DIGEST", "detail": "snapshot_digest must be sha256:<64 hex>"})
    if not scan_scope:
        blockers.append("empty_scan_scope")
        gaps.append({"code": "GAP-EMPTY-SCOPE", "detail": "scan_scope must declare at least one path"})
    if stale:
        blockers.append("stale_snapshot")
        gaps.append({"code": "GAP-STALE-SNAPSHOT", "detail": "snapshot is stale relative to repository HEAD"})
    if missing_deps:
        blockers.append("incomplete_dependencies")
        gaps.append({"code": "GAP-MISSING-DEPS", "detail": f"missing dependencies: {', '.join(missing_deps)}"})
    if unknown_languages:
        blockers.append("unknown_language")
        gaps.append({"code": "GAP-UNKNOWN-LANGUAGE", "detail": f"unsupported languages: {', '.join(unknown_languages)}"})

    gaps_report = {
        "schema": GAPS_SCHEMA,
        "head_sha": head_sha,
        "scan_scope": scan_scope,
        "open_count": len(gaps),
        "gaps": gaps,
    }
    report_body = {
        "schema": REPORT_SCHEMA,
        "head_sha": head_sha,
        "snapshot_digest": snapshot_digest,
        "scan_scope": scan_scope,
        "symbol_evidence": symbol_evidence,
        "languages": languages,
        "status": "blocked" if blockers else "evidence_ready",
        "blockers": blockers,
        "auto_recommendation_allowed": not blockers,
        "mutation_authorized": False,
        "gaps_report": gaps_report,
    }
    report_body["report_digest"] = _canonical_digest(report_body)
    return report_body
