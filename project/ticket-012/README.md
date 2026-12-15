# Ticket 012: Adopt wellmanifest/docs metadata in .governance/docs.json

- **ID**: ticket-012
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Add repository-bound `wellmanifest/docs` adoption metadata in `.governance/docs.json` (resolving `GOV-DOCS-MISSING` in `wellman check`) and update `TODO.md` across `ticket-009`–`ticket-012` (`governance` workstream, disjoint from `ticket-010` and `ticket-011`).

## Acceptance criteria

- [x] AC-01: `.governance/docs.json` validates cleanly with `wellman.docs_adoption.validate_adoption(Path("."), required=True) == []`.
- [x] AC-02: `wellman check --json` reports zero `GOV-DOCS-MISSING` errors.
- [x] AC-03: `./project/governance-check.sh --base main` passes with `0 errors, 0 warnings`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
