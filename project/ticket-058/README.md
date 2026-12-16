# Ticket 058: Select tests for private SLM targets through same-module callers

- **ID**: ticket-058
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to continue the GitEv pilot on another semcod library and fix defects found. The semcod/swop pilot showed that private targets reached only through public entry points get no focused tests. Fall back to same-module public callers (bounded depth) and record the route in `tests.via`.

## Acceptance criteria

- [x] AC-01: A private target without direct test hits selects tests of its same-module public callers, at most three calls away, and records them in `via`.
- [x] AC-02: Direct hits, public targets and plans without module source keep the previous selection.
- [x] AC-03: On the swop pilot the focused selection fails 6 tests before the fix and passes 23/23 after it.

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
