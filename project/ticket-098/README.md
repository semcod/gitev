# Ticket 098: Sync refactoring programme and ApiFit execution plan status through Wave 40

- **ID**: ticket-098
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-22

## Goal and scope

Update `docs/refactoring/gitev-refactoring-programme.md` and `docs/refactoring/apifit-nl-execution-plan.md` to reflect verified merged status through Wave 40 (G6 `PLF-26088` / `#87` done, `PLF-041` closed after `PLF-045`, `PLF-049` `#100`, `PLF-015`/`016`/`021`/`023` merged, `PLF-048` 13/24 cross-store edges satisfied) and exact active blockers. Documentation-only scope; no runtime code or foreign worktree changes.

## Acceptance criteria

- [x] AC-01: Update `docs/refactoring/gitev-refactoring-programme.md` G6 state (`#87`, `PLF-26088`) and increment `version` to `5`.
- [x] AC-02: Update `docs/refactoring/apifit-nl-execution-plan.md` status tables through Wave 40 and increment `version` to `4`.
- [x] AC-03: Pass pinned `wellmanifest/docs` `check.py`, `./project/governance-check.sh --base main`, and `wellman check` cleanly.

## Tracking boundary

This directory contains the minimal reviewed intent and validation criteria for `ticket-098`.
