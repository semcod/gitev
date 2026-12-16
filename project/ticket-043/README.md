# Ticket 043: Use D1 2B System One for local GitEv repair and qualify Qwen 3.5 4B

- **ID**: ticket-043
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION covers continuing the local GitEv check from
ticket-041 with native D1 2B decisions and Qwen 3.5 4B repairs. Reuse the
System One transport merged in PR #41. Preserve model identity, explicit policy
bindings, abstention and independent validation. No deployment.
On 2026-12-16 the user extended authorization under PLF-001 to commit,
push the ticket branch, open a PR and request independent review and merge.
Docker checks covered three controlled import regressions in copies of the
GitEv sources. The report in ticket 041 records details and limitations.

## Acceptance criteria

- [x] AC-01 Select Qwen through a single bounded D1 System One call and reject invalid evidence or model substitutions.
- [x] AC-02 Qualify the active pair even when the local D1 catalog entry has no digest, without claiming verified weights.
- [x] AC-03 Check project suites, live model qualification and a disposable import repair with unchanged originals.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 64/100 |
| Complexity | L |
| Estimated effort | 90 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
