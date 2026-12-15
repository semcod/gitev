# Ticket 010: Replace networkx SCC with stdlib Tarjan in convergence metrics

- **ID**: ticket-010
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Replace the optional `networkx` import in `semcod/gitev/gitev/convergence.py` `metrics()` with pure-stdlib iterative Tarjan's strongly connected components (`_strongly_connected_components`), and add `test_cyclic_repository_groups()` in `semcod/gitev/tests/test_convergence.py`, so `make check` runs with zero failures in offline environments without optional `[graph]` dependencies (`ifuri-onedev-pr-executor-2`).

## Acceptance criteria

- [x] AC-01: `gitev.convergence.metrics()` has zero dependency on `networkx`.
- [x] AC-02: `make PYTHON=.venv/bin/python check` passes completely.
- [x] AC-03: `make PYTHON=/usr/bin/python3 check` passes completely without `networkx` or `hypothesis`.
- [x] AC-04: `./project/governance-check.sh --base main` passes with `0 errors, 0 warnings`.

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
