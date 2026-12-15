# Ticket 004: Register model_repair refactoring contract and RC2.4-RC3.1 notes

- **ID**: ticket-004
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Register the `refactor.model_repair` typed contract and conditions in `wellmanifest/refactoring/` (`catalog.json`, `conditions.py`, `contracts.py`, `operation-contracts.json`, tests) and add the `RC2.4.md`, `RC2.5.md`, `RC3.md`, `RC3.1.md`, `RC3-FINAL.md` qualification notes.

## Acceptance criteria

- [x] AC-01: `python -m unittest discover -s tests` in `wellmanifest/refactoring` passes (`46` tests `OK`).
- [x] AC-02: `./project/governance-check.sh --base main` passes (`GOV-PASS`, 0 errors, 0 warnings).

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
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
