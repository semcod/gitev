"""Gated SLM proposal contract separating suggestions, tests, rollback, and authority (GV-02)."""
from __future__ import annotations

import copy
from typing import Any

SCHEMA = "semcod.gitev.slm-proposal/v1"
ALLOWED_MODES = frozenset({"Config", "Adapter", "Refactor", "No-fit"})


def build_slm_proposal(
    *,
    mode: str,
    summary: str,
    plan_accepted: bool = False,
    raw_secret_access: bool = False,
    mutation_requested: bool = False,
    diff_preview: str = "",
    test_command: str = "",
    rollback_steps: list[str] | None = None,
) -> dict[str, Any]:
    """Validate and wrap an SLM change suggestion without granting mutation or secret authority."""
    if mode not in ALLOWED_MODES:
        raise ValueError(f"unsupported mode {mode!r}; expected one of {sorted(ALLOWED_MODES)}")
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("summary must be a non-empty string")
    if raw_secret_access:
        raise PermissionError("SLM proposal cannot access raw secrets")
    if mutation_requested:
        raise PermissionError("SLM proposal cannot grant mutation authority")

    worktree_diff_allowed = bool(plan_accepted and mode != "No-fit" and diff_preview.strip())
    return {
        "schema": SCHEMA,
        "mode": mode,
        "summary": summary.strip(),
        "plan_accepted": bool(plan_accepted),
        "raw_secret_access": False,
        "mutation_authorized": False,
        "worktree_diff": {
            "allowed": worktree_diff_allowed,
            "target": "isolated_worktree_only",
            "preview": diff_preview if worktree_diff_allowed else "",
            "applied": False,
        },
        "verification": {
            "separate_from_suggestion": True,
            "status": "NOT_RUN",
            "command": test_command,
        },
        "rollback": {
            "separate_from_suggestion": True,
            "steps": copy.deepcopy(list(rollback_steps or ["revert isolated worktree commit"])),
        },
    }
