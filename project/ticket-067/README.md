# Ticket 067: Escalate SLM runner jobs to stronger models when a reply fails verification

- **ID**: ticket-067
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue, test, fix and merge GitEv work (programme item G3). Escalation between models was manual in both pilots.

## Acceptance criteria

- [x] AC-01: `run --escalate MODEL` (repeatable, up to four distinct models) tries models in order per job.
- [x] AC-02: A reply is written only after the in-memory preview checks pass; rejected replies go to `rejected/` with the reason in the receipt, and nothing is executed.
- [x] AC-03: Live on diagit: qwen3.5:4b was rejected (expected one function) and qwen3:8b was written after 402 s.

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
