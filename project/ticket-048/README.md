# Ticket 048: Plan bounded SLM refactoring sandboxes with addressed source ranges and focused tests

- **ID**: ticket-048
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request for small-model refactoring. Add an opt-in GitEv Python module, test selection, offline preview and a reproducible local evaluation. Document Koru integration without editing its active pilot or changing inference defaults.

## Acceptance criteria

- [x] AC-01: Bound one model request to a named function or complete statements and stable source addresses.
- [x] AC-02: Isolate test inputs, plan focused unit and E2E checks and reject stale or escaping edits.
- [x] AC-03: Compare bundled and split requests on local fixtures and document adoption limits.

[Pilot, measurement protocol, and Koru integration guide](../../semcod/gitev/docs/slm-slices.md).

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
