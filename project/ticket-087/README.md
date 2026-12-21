# Ticket 087: Preserve closure cells and suppressed writes in GitEv extraction

- **ID**: ticket-087
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under continuation of the GitEv refactoring
evaluation. Stop two locally reproduced regressions in deterministic extraction.
The open observations GITHUB-89 / PLF-37205 and GITHUB-90 / PLF-37206 remain
planning evidence. No external issue updates, promotion, CLI changes or edits
to the old ticket 084 checkout.

## Acceptance criteria

- [x] AC-01: Reproduce both closure directions, lambda and nested def changes.
- [x] AC-02: Reject movement across a shared cell while preserving stable captures.
- [x] AC-03: Reject partial visible writes under suppression, including custom exits.
- [x] AC-04: Prove refusal before output, keep safe controls and rerun isolated comparisons.

## Verification

The full GitEv package passed 631 tests and 10 subtests with the local
TellMesh adapters available. The regression module covers binding in both
directions, nested annotations, class scope, pattern matching, delayed reads,
and custom context managers. Differential checks on 416 synthetic programs
exercised 4,827 selections. All 3,597 accepted selections matched on both
inputs. In separate isolated comparisons, 7 unsafe selections were refused
before output and 11 controls matched on 22 calls. These cases do not prove
equivalence for arbitrary Python or dynamic replacement of built-ins.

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
