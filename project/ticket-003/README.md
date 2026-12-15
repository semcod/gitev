# Ticket 003: Implement RC3 authenticated runtime and operator grant CLI

- **ID**: ticket-003
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Deliver the RC2.4–RC3-FINAL `semcod/gitev` runtime and test updates (`recipe_execute.py`, `runtime_launcher.py`, `session_orchestrator.py`, `grant_files.py`, `operator_grant.py`, `pyproject.toml`, and updated/new unit + E2E tests).

## Acceptance criteria

- [x] AC-01: `pytest -q tests` passes (`307 passed, 8 subtests passed`).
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
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
