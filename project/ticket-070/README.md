# Ticket 070: Carry parameter annotations into extracted helpers and report untyped names

- **ID**: ticket-070
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue, test, fix and merge GitEv work. Delivering the diagit extraction failed strict mypy because extracted helpers had no annotations.

## Acceptance criteria

- [x] AC-01: Inputs that are parameters keep their annotation; *args and **kwargs become tuple and dict types; a helper without results gets -> None.
- [x] AC-02: The receipt lists names and results that still need a type in `untyped`.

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
| Estimated effort | 50 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
