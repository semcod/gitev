# Ticket 069: Wrap long extracted signatures and call sites

- **ID**: ticket-069
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue, test, fix and merge GitEv work. On planfile the extracted call site for a nine-argument helper was about 170 characters against a 100-character project limit.

## Acceptance criteria

- [x] AC-01: `extract --width N` (default 99) wraps a longer helper signature or call site one argument per line with a trailing comma.
- [x] AC-02: Output that fits is unchanged (the diagit candidate is byte-identical).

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
