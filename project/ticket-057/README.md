# Ticket 057: Batch Python blob reads for GitEv history scans

- **ID**: ticket-057
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

Optimize GitEv history scanning on real repositories by reading Python blobs in batches. The SLM pilot remains separate in ticket-056.

## Acceptance criteria

- [x] AC-01: Preserve event and parser semantics for additions, changes, renames and deletions while limiting blob reads to one subprocess per Python commit.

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

## Local measurements

Compared identical events from the 30 most recent non-merge commits on
each pinned history with the same Python AST parser. Four paired runs per
repository alternated order. All 24 UriBus intervals were measured by
semcod/bottlenecks. Times are local medians and include AST parsing.

| Repository and head | Before | After | Blob subprocesses |
| --- | ---: | ---: | ---: |
| Cotutorial bebd6d5 | 4180 ms | 3413 ms | 126 → 24 |
| curllm 64c20c1 | 3095 ms | 2155 ms | 216 → 17 |
| GitEv 6b6403d | 2059 ms | 1156 ms | 236 → 19 |

Memory use scales with the changed Python blobs in one commit.
