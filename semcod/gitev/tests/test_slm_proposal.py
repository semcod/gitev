"""Tests for gated SLM proposal contract (GV-02)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from gitev.slm_proposal import build_slm_proposal  # noqa: E402


def test_worktree_diff_requires_accepted_plan_and_keeps_tests_and_rollback_separate() -> None:
    pending = build_slm_proposal(
        mode="Adapter",
        summary="Wrap external field rename",
        plan_accepted=False,
        diff_preview="--- a/x.py\n+++ b/x.py\n",
        test_command="pytest -q",
    )
    assert pending["worktree_diff"]["allowed"] is False
    assert pending["worktree_diff"]["applied"] is False
    assert pending["mutation_authorized"] is False
    assert pending["verification"]["status"] == "NOT_RUN"
    assert pending["verification"]["separate_from_suggestion"] is True
    assert pending["rollback"]["separate_from_suggestion"] is True

    accepted = build_slm_proposal(
        mode="Adapter",
        summary="Wrap external field rename",
        plan_accepted=True,
        diff_preview="--- a/x.py\n+++ b/x.py\n",
    )
    assert accepted["worktree_diff"]["allowed"] is True
    assert accepted["worktree_diff"]["applied"] is False

    no_fit = build_slm_proposal(
        mode="No-fit", summary="Incompatible effect", plan_accepted=True, diff_preview="x"
    )
    assert no_fit["worktree_diff"]["allowed"] is False


def test_rejects_raw_secret_access_mutation_and_unknown_mode() -> None:
    with pytest.raises(PermissionError):
        build_slm_proposal(mode="Config", summary="x", raw_secret_access=True)
    with pytest.raises(PermissionError):
        build_slm_proposal(mode="Refactor", summary="x", mutation_requested=True)
    with pytest.raises(ValueError):
        build_slm_proposal(mode="AutoApply", summary="x")
