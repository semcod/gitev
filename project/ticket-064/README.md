# Ticket 064: Normalize fenced and column-zero SLM replies and name the failing slice

- **ID**: ticket-064
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to plan and improve GitEv (programme item G2). In the swop pilot 4 of 6 replies were rejected for format, not content; the diagit pilot hit the same fence and opaque error.

## Acceptance criteria

- [x] AC-01: Preview strips exactly one enclosing Markdown fence and re-indents a column-zero method, and records each as a warning.
- [x] AC-02: A reply error names the slice URN; the syntax retry hint mentions fences and indentation.
- [x] AC-03: Pilot report `docs/slm-pilot-swop.report.json` records six attempts and which ticket fixed each finding.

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
| Estimated effort | 56 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
