# Ticket 102: Return nonzero CLI exit code for non-written gitev.slm run jobs

- **ID**: ticket-102
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-22

## Goal and scope

Fixes `semcod/gitev:PLF-009`: make `python -m gitev.slm run` return exit code `0` only when all scheduled jobs have `status == "written"`, returning `1` for `error`, `incomplete`, `rejected`, `kept` (aligned with Planfile `blocked`), unknown statuses, empty job lists, and mixed batches, while keeping stdout valid machine-readable JSON and `compare` unaffected.

## Acceptance criteria

- [x] AC-01: `gitev.slm.__main__.main(["run", ...])` returns `0` iff all jobs are `written`, otherwise `1`, keeping stdout JSON-only.
- [x] AC-02: Offline mocked-transport tests in `semcod/gitev/tests/test_slm_cli_exit.py` cover direct, mixed, escalation, Planfile-bound, invalid-arg, and compare cases.
- [x] AC-03: Full `semcod/gitev/tests` suite, `./project/governance-check.sh --base main`, and `wellman check` pass cleanly.

## Tracking boundary

This directory stores only the bounded intent and validation criteria for `ticket-102`.
