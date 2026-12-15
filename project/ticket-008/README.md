# Ticket 008: Update README and TODO for RC3.2-RC3.3

- **ID**: ticket-008
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Update root `README.md` for RC3.2–RC3.3 documentation (`demo`, `demo-prepare`, `qualify-podman`) and mark the RC3.2/RC3.3 delivery checklist item completed in `TODO.md` across `ticket-007` and `ticket-008` (`governance` workstream, zero overlap with `ticket-007`).

## Acceptance criteria

- [x] AC-01: Root `README.md` updated to the audited RC3.2/RC3.3 revision (`sha256:4f4253030ee935fd18c7c84a05b38ec8a93134c1fd65a769db46252daab05bcf`).
- [x] AC-02: `TODO.md` updated with RC3.2/RC3.3 delivery status (`ticket-007`, `ticket-008`) without touching `project/TICKETS.md`.
- [x] AC-03: `./project/governance-check.sh --base main` passes with `0 errors, 0 warnings`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 40/100 |
| Complexity | M |
| Estimated effort | 40 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
