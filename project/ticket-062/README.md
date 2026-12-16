# Ticket 062: Add gitev.slm stage: overlay a verified preview on a full tracked copy so checks can run

- **ID**: ticket-062
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue and fix GitEv. Preview keeps only changed files and selected tests, so every pilot copied the project tree by hand before running the full suite.

## Acceptance criteria

- [x] AC-01: `python -m gitev.slm stage` copies tracked files (git ls-files at the checkout root, a filtered walk otherwise) and overlays the verified candidates.
- [x] AC-02: It refuses source drift, another pin, a tampered baseline and a candidate that does not compile, before creating the output.
- [x] AC-03: On the swop pilot the staged tree equals the manually built eval tree and the full suite passes (192 passed, 5 skipped).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 53 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
