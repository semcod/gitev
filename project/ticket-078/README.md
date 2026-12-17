# Ticket 078: Export Planfile run evidence from GitEv SLM

- **ID**: ticket-078
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

Add a Planfile event stream to one pinned GitEv SLM slice. Preserve local-only behavior of the ordinary SLM command. The worker retains the event stream and submits each payload to Planfile's existing observation endpoint.

## Acceptance criteria

- [ ] AC-01: A matching binding emits correlated start, observed model and finish events for one verified slice.
- [ ] AC-02: Invalid bindings and event-file reuse fail before a model call. Errors produce a bounded reason code and no credentials.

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
