# Ticket 068: Add deterministic extract-function refactoring for long functions

- **ID**: ticket-068
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue, test, fix and merge GitEv work (programme item G4, deterministic part). Both local models broke behaviour on an 82-line extraction, so long functions need a model-free first step.

## Acceptance criteria

- [x] AC-01: `gitev.slm extract` moves complete statement ranges into private helpers with inputs, outputs and flagged returns, and refuses what it cannot prove.
- [x] AC-02: A self-check compares the helper body with the block after the return rewrite; `stage --extraction` checks the source digest.
- [x] AC-03: Outside Git, `stage` keeps project dot-files and skips only tool artefacts and GitEv's own directories.
- [x] AC-04: Pilots on diagit and planfile keep their full suites at the baseline result (report `docs/slm-extract-blocks.report.json`).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | L |
| Estimated effort | 62 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
