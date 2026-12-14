# Ticket 001: Adopt wellmanifest new-project governance

- **ID**: ticket-001
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-14

## Goal and scope

Adopt `wellmanifest/new-project` (`v0.20.176`, commit `fbb3607dee7f8048f9b960e6d38a3d64dfb49949`), Git hooks, and `wellman` baseline requirements for `semcod/gitev` without modifying application code, tests, or `VERSION`.

## Acceptance criteria

- [x] AC-01: `./scripts/install-agent-hosts.sh` activates `.githooks` and pre-commit/commit-msg/pre-push pass under the ticket lease.
- [x] AC-02: `./project/governance-check.sh --base main` passes (`GOV-PASS`, 0 errors).
- [x] AC-03: `wellman adopt auto` registers the `baseline` requirements; remaining `GOV-DOCS-MISSING` and `GOV-LOGS-MISSING` follow-ups are tracked in `TODO.md`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 68/100 |
| Complexity | L |
| Estimated effort | 121 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
