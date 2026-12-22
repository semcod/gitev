# Ticket 101: Adopt wellmanifest/new-project v0.20.181 to clear merged released pending-delta

- **ID**: ticket-101
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-22

## Goal and scope

Upgrade `semcod/gitev` immutable governance standard adoption from `0.20.176` (`fbb3607dee7f8048f9b960e6d38a3d64dfb49949`) to published release `0.20.181` (`fb6712fd38e21c708206573698c9a0296abcac7a`, tracked by `wellmanifest/new-project:NP-095`), bringing in `#810` (`ticket-553`) so `work_start_check.py` clears stale `pending-delta` claims on already squash-merged, terminal-receipt-verified, lease-released checkouts without deleting preserved foreign worktrees (`semcod/gitev:PLF-009` unblocker).

## Acceptance criteria

- [x] AC-01: Apply `goal governance adopt --upgrade` for exact published revision `fb6712fd38e21c708206573698c9a0296abcac7a` (`v0.20.181`) within the allocator's planned paths.
- [x] AC-02: Pass `goal governance adopt --check`, `./project/governance-check.sh --base main`, and `wellman check` cleanly.

## Tracking boundary

This directory stores only the bounded intent and validation criteria for `ticket-101`.
