# Ticket 026: Integrate change leases through TellMesh lease:// URI adapter

- **ID**: ticket-026
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Integrate `semcod/gitev` change-lease operations through TellMesh's extracted
`lease://` capability pack (`tellmesh/urilease`) via `gitev.lease_mesh.TellMeshLeaseClient`,
preserving fail-closed local operation when `tellmesh/urilease` is absent and
never granting publication authority.

## Acceptance criteria

- [x] AC-01: `semcod/gitev/gitev/lease_mesh.py` validates `lease://` URIs and loopback endpoints (`127.0.0.1`/`localhost`/`::1`), fails closed when unconfigured (`tellmesh_lease_provider_unavailable`), and supports `uri_control` `Runtime`, loopback HTTP `/uri/call`, and `urilease` DB backends.
- [x] AC-02: `semcod/gitev/tests/test_lease_mesh.py` passes both standalone (`make check` under `.venv` and `/usr/bin/python3`) and live end-to-end against `tellmesh/urilease` + `uri_control.edge.runtime.Runtime`.
- [x] AC-03: `./project/governance-check.sh --base main` and `wellman check --json` pass after commit.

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
