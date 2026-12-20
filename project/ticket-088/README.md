# Ticket 088: Normalize safe local imports in small model function replies

- **ID**: ticket-088
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to improve small-model refactoring, continue testing, and execute the sequential Planfile programme. PLF-010 owns this bounded change. Recover complete function replies with an accidentally module-level import only when conservative scope checks permit localization; revalidate the candidate and keep raw and written hashes. Do not change extraction or model routing.

## Acceptance criteria

- [x] AC-01: The previously rejected Qwen reply with a referenced standard-library import is localized and passes the existing preview.
- [x] AC-02: Preserve docstrings and reject unsafe or ambiguous binding cases; keep escalation behavior.
- [x] AC-03: Preserve raw response evidence and verify written hashes, full tests and governance.

## Verification

Focused tests: 50 passed. Full `make check`: 669 passed, 3 skipped, 10 subtests passed. The same five-function synthetic pilot via OQLLM `qwen3.5:4b` returned five complete replies; `ticket_id` was normalized, all five passed isolated Willbench checks. Governance check passed. The preview still requires behavior testing for each target; import relocation can change evaluation time.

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
