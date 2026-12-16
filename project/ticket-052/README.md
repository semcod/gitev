# Ticket 052: Keep the GitEv live diff inside the selected project during nested sandbox runs

- **ID**: ticket-052
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION to continue the GitEv pilot and fix observed regressions. A sandbox without its own Git metadata inherited the outer checkout in the live F5 view. Bind the read to the selected Git root, including linked worktrees. Submit for independent review.

## Acceptance criteria

- [x] AC-01: An unversioned nested sandbox must never show changes from the enclosing checkout.
- [x] AC-02: Retain staged and unstaged diffs for a project root and support a linked worktree.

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
