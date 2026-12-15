# Ticket 006: Allow Python scripts in application workstream

- **ID**: ticket-006
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Add `"scripts/*.py"` to `coordination.workstreams.application.ownedPaths` in `.governance/manifest.json` (strictly additive, non-overlapping with `governance`'s `scripts/install-agent-hosts.sh` and `scripts/runtime.sh`) so `scripts/demo.py`, `scripts/podman_qualify.py`, `scripts/test_demo.py`, and `scripts/test_podman_qualify.py` can be delivered on `application` tickets.

## Acceptance criteria

- [x] AC-01: `./project/governance-check.sh --base main` passes (`GOV-PASS`, 0 errors, 0 warnings).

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
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
