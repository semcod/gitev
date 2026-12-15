# Ticket 027: Document TellMesh lease:// extraction and integration ADR

- **ID**: ticket-027
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Document the extraction of `wellmanifest.change-lease/v1` lifecycle management into
dedicated TellMesh repository `tellmesh/urilease` (`lease://`) and its integration
into `semcod/gitev` via `gitev.lease_mesh` (`semcod/gitev#26`) in a governed
`wellmanifest/docs` architecture decision record (`docs/decisions/tellmesh-lease-integration.md`),
indexed in `docs/README.md`.

## Acceptance criteria

- [x] AC-01: `wellmanifest/docs` `check.py --prepare` executed before authoring and `check.py --complete` passes after commit with `ok: true, ready: true, findings: []`.
- [x] AC-02: `docs/decisions/tellmesh-lease-integration.md` is indexed in `docs/README.md` with exact source revisions for `tellmesh/urilease` (`bb2d204e`) and `semcod/gitev#26` (`c4224739`).
- [x] AC-03: `./project/governance-check.sh --base main` (`GOV-PASS`) and `wellman check --json` (`valid: true, error_count: 0`) pass after commit.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
