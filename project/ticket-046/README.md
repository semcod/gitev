# Ticket 046: Allow explicit Qwen 3.5 4B selection in gitev-orchestrate

- **ID**: ticket-046
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under PLF-004 continues the local verification
from PLF-003. Allow the operator to restrict D1 to a single generator with
`gitev-orchestrate --model qwen3.5:4b`. Keep the existing selection order
when the flag is omitted. Under PLF-005 the user authorized a local commit,
branch push, pull request and independent validation for merge. Deployment
remains outside the scope of this ticket.

## Acceptance criteria

- [x] AC-01 Accept an explicit supported generator in the CLI and Python API.
- [x] AC-02 Preserve the default order, model budget, opt-in and stop conditions.
- [x] AC-03 Verify the explicit Qwen 3.5 4B path with D1 and Docker locally.

## Local verification

The CLI left the candidate unchanged without `--apply`. With `--apply`,
`--budget 2` and `--model qwen3.5:4b`, D1 selected Qwen and the proposed
repair restored the original function byte for byte. All three fixture tests
passed in Docker. The full suite passed 471 tests and 10 subtests. The
separate refactoring suite passed 46 tests.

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
