# Ticket 065: Add SLM extraction mode: whole-function slices may add new private helpers

- **ID**: ticket-065
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to plan and improve GitEv (programme item G4). In the diagit pilot qwen3.5:4b split an 82-line function into helpers, which function mode rejected.

## Acceptance criteria

- [x] AC-01: `plan --extract` is opt-in and pinned through the job and its prompt; existing plans keep their pins.
- [x] AC-02: Preview accepts only new private, undecorated, non-shadowing helpers before the unchanged target and inserts them into the parent AST.
- [x] AC-03: The diagit pilot report records three attempts; the full suite rejected both extraction candidates.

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
