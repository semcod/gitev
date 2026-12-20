# Ticket 091: Refresh GitEv refactor candidates from live Projan analysis libraries

- **ID**: ticket-091
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the 2026-12-20 request to investigate
the libraries behind Projan and keep GitEv refactoring targets fresh.
Read the live Python metrics and cross-check the supplied fixop report.
Exercise repeated updates and a bounded local proposal without changing
fixop, existing queues, GitEv 084 or upstream tools. No model dispatch,
scheduling, approval, publication or target promotion.

## Acceptance criteria

- [x] AC-01: Compare Projan scope, code2llm, reDUP and Prefact signals on live inputs.
- [x] AC-02: Refresh findings on source changes, reject stale evidence and demonstrate idempotence.
- [x] AC-03: Bind an explicit refactoring plan to verified source and tests, then measure an isolated change.
- [x] AC-04: Test failures, scope, repeatability and the real environment. Document usage and limits.

## Local validation

[Operator guide](../../semcod/gitev/PROJAN.md). GitEv passed 674 tests and
10 subtests, including 51 adapter checks. Four isolated fixop changes passed
the same 102 tests per revision plus 2,741 paired scenarios in total.
Only the deploy example removed a finding without adding new ones.
The project and its 20 report artifacts remained unchanged.
The private evidence is bound to receipt:sha256:c1c2082ebad7a0b4b45b2b7e3c0a49b847c90945d80b0a7bc38b01c129f6dbb4.
The shared documentation index remains reserved by ticket-086.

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
