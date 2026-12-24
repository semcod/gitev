"""Tests for pinned HEAD snapshot evaluation and separate gap reporting (GV-01)."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from gitev.pinned_snapshot import evaluate_pinned_snapshot  # noqa: E402


def _snapshot() -> dict:
    return {
        "head_sha": "357f4f6fae753723a6eb2ead123e1f8c41007e85",
        "snapshot_digest": "sha256:" + "a" * 64,
        "scan_scope": ["gitev/pinned_snapshot.py", "tests/"],
        "stale": False,
        "missing_dependencies": [],
        "languages": ["python"],
        "symbols": [
            {
                "symbol": "evaluate_pinned_snapshot",
                "file": "gitev/pinned_snapshot.py",
                "line": 22,
                "language": "python",
                "evidence_sha256": "b" * 64,
            }
        ],
    }


def test_identical_snapshot_is_deterministic_and_non_mutating() -> None:
    snap = _snapshot()
    before = copy.deepcopy(snap)
    first = evaluate_pinned_snapshot(snap)
    second = evaluate_pinned_snapshot(snap)
    assert snap == before
    assert first == second
    assert first["status"] == "evidence_ready"
    assert first["auto_recommendation_allowed"] is True
    assert first["mutation_authorized"] is False
    assert first["gaps_report"]["open_count"] == 0


@pytest.mark.parametrize(
    ("mutation", "expected_blocker"),
    [
        ({"stale": True}, "stale_snapshot"),
        ({"missing_dependencies": ["tree-sitter-custom"]}, "incomplete_dependencies"),
        ({"languages": ["cobol"]}, "unknown_language"),
        ({"head_sha": "main"}, "unpinned_head"),
    ],
)
def test_stale_incomplete_unknown_language_and_unpinned_block_recommendation(
    mutation: dict, expected_blocker: str
) -> None:
    snap = _snapshot()
    snap.update(mutation)
    report = evaluate_pinned_snapshot(snap)
    assert report["status"] == "blocked"
    assert report["auto_recommendation_allowed"] is False
    assert report["mutation_authorized"] is False
    assert expected_blocker in report["blockers"]
    assert report["gaps_report"]["open_count"] >= 1
