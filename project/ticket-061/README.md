# Ticket 061: Add an optional-dependency matrix to SLM checks

- **ID**: ticket-061
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to plan and improve GitEv (programme item G5). In the swop pilot a small-model reply passed the tests but broke the path without the optional doql package.

## Acceptance criteria

- [x] AC-01: `plan --optional PACKAGE` adds one `dependency_matrix` run per package to checks, reproduced by `preview`.
- [x] AC-02: `-p gitev.slm.block` with `GITEV_BLOCK_MODULES` makes the package unimportable for that run only.
- [x] AC-03: On the swop pilot the blocked run fails the hidden-regression reply (22 of 23) and passes the original and the accepted reply.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | L |
| Estimated effort | 64 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
