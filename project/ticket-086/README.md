# Ticket 086: Document Koru and Willman GitEv pilot

- **ID**: ticket-086
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under continuation of the GitEv evaluation.
Document bounded Koru and Willman routing and the observed pilot in GitEv,
with operator checks and limitations. No changes to the CLI, runtime, ticket
084, synchronization or publication.

## Acceptance criteria

- [x] AC-01: Explain controller setup, eligibility and stopping conditions.
- [x] AC-02: Report the two-task pilot, live evidence and offline checks separately.
- [x] AC-03: Verify repeatable commands, limits, and what can be reused.
- [x] AC-04: Index both documents and check them against the adopted standard.

## Local validation

Both indexed documents pass the adopted WellManifest preparation and completion
checks. The operator commands inspected one real idle project without queue
mutation. Two observed API replies, the no-op third cycle, offline Docker
regression controls, and local test-only copies of Pactfix were checked against
private receipts. No externally published changes or ticket closures.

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
