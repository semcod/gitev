# Ticket 094: Use optional Sorust co-change kernels in GitEv analysis

- **ID**: ticket-094
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under PLF-026, following merged PLF-025. Route the normal GitEv history analysis through the optionally installed refactor-kernels distribution, retaining the existing dependency-free reference path and report shape. Preserve streaming and surface installed-artifact integrity or dependency errors.

## Acceptance criteria

- [x] AC-01: Existing analysis report and order are identical with and without the installed kernel.
- [x] AC-02: Preserve generator input and fallback where the optional distribution is absent.
- [x] AC-03: Verify on real Git history and through existing tests.

## Verification and use

- Exact serialized report equality for all 305 captured Git history events against the original GitEv analysis: 7,492 hotspots, 336 coupling edges and 28 component candidates.
- The support threshold now filters pairs before the ratio calculations. Fifteen interleaved runs on CPython 3.12: median paired speedup 1.53× with the native kernel, 1.45× with the existing Python fallback. The timing starts with loaded events and includes report generation.
- `make check` without the installed distribution: 687 passed, 11 skipped, 10 subtests passed. GitEv suite with the installed CPython 3.12 wheel: 617 passed, 9 skipped, 10 subtests passed. Combined focused package and integration tests: 22 passed.
- Install the matching Sorust and refactor-kernels wheels into the same environment as GitEv. Existing `gitev` command and `analyze(events)` automatically use an installed kernel. Environments without the distribution use the built-in Python implementation. Installed-artifact failures propagate to the caller.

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
