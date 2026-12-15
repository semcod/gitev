# Ticket 011: Align root VERSION to 0.7.16.dev0 and add docs index

- **ID**: ticket-011
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Align root `VERSION` (`0.7.16.dev0`) with `semcod/gitev/pyproject.toml` and create `docs/README.md` indexing the repository's canonical documentation per `wellmanifest/docs` (`integration` workstream).

## Acceptance criteria

- [x] AC-01: Root `VERSION` equals `0.7.16.dev0`.
- [x] AC-02: `docs/README.md` indexes existing repository documentation and runbooks.
- [x] AC-03: `./project/governance-check.sh --base main` passes with `0 errors, 0 warnings`.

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
