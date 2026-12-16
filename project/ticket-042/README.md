# Ticket 042: Route GitEV architecture choices and strategy benchmarks through OQLLM D1 2B

- **ID**: ticket-042
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to retire d1:3b across the ecosystem and use OQLLM. Route hotspot decisions, architecture projections and benchmark strategy selection via OQLLM System One.

## Acceptance criteria

- [ ] AC-01: Send only bounded typed D1 2B choices to loopback OQLLM. Keep Qwen generation separate. Preserve evidence, abstention, budgets and revision checks. Do not authorize execution or modify signed repair profiles.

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
| Estimated effort | 77 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
