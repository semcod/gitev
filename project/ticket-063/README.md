# Ticket 063: Stream SLM runner responses and record per-job endpoint errors

- **ID**: ticket-063
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue and fix GitEv. In the diagit pilot the local oqllm proxy cut a 408 s qwen3:8b answer at its 180 s upstream limit (HTTP 502) and the runner aborted without naming the slice or writing a receipt.

## Acceptance criteria

- [x] AC-01: The runner streams NDJSON chunks, so the timeout bounds each read and a slow but progressing answer completes.
- [x] AC-02: An endpoint error, an error chunk or a stream without its final chunk is recorded per job (`status: error`, URN) and the run continues; nothing is written for that job.
- [x] AC-03: Answers are capped at 256 KiB.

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
