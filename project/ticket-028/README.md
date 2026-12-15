# Ticket 028: Wire TellMesh lease:// into runtime_launcher and CLI script

- **ID**: ticket-028
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Wire TellMesh `lease://` integration into `semcod/gitev` CLI entrypoints:
- Register `gitev-lease-mesh = "gitev.lease_mesh:main"` in `semcod/gitev/pyproject.toml`.
- Add `--lease-endpoint` probe (`tellmesh_lease` health status) to `runtime_launcher doctor` and add `runtime_launcher lease` (`health` / `get`) delegating to `TellMeshLeaseClient` with `publication_authorized: False`.
- Add loopback HTTP & fail-closed tests in `semcod/gitev/tests/test_runtime_launcher.py`, and pass `events_path=tmp_path / "events.jsonl"` in `semcod/gitev/tests/test_lease_mesh.py` so live `uri_control` tests do not write outside pytest temp directories.

## Acceptance criteria

- [x] AC-01: Scope matches `ticket-028` plan for TellMesh `lease://` CLI & launcher integration.
- [x] AC-02: Tests verify unconfigured fail-closed behavior and live loopback `doctor` / `lease` delegation.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 53 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
