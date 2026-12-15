---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "tellmesh-lease-integration",
  "kind": "decision",
  "version": 1,
  "title": "Extract Change-Lease Lifecycle into TellMesh urilease (lease://)",
  "status": "implemented",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-15",
  "review_after": "2027-03-15",
  "source_revision": "13c5a97c8a42fe8c09f08748acdd3aec27169e6f",
  "affected_repositories": [
    "semcod/gitev",
    "tellmesh/urilease"
  ],
  "evidence": [
    "https://github.com/tellmesh/urilease/commit/bb2d204e52070eec5d9f7431260ac8243e65e3d5",
    "https://github.com/semcod/gitev/pull/26"
  ]
}
---

# Decyzja: Extract Change-Lease Lifecycle into TellMesh urilease (lease://)

<!-- docs:section context -->
## Context

Multi-agent ticket execution in `semcod/gitev` relies on `wellmanifest.change-lease/v1` CAS fencing, single-live-writer isolation, and verified terminal settlement. Storing and enforcing leases solely via repository-local scripts coupled lease orchestration to individual checkouts and exposed a bug in `.governance/change_lease_check.py` where deleting already-merged ticket branches failed `GOV-CHANGE-LEASE-001` after local leases were retired. The TellMesh ecosystem (`uricontrol` / `urisys`) already isolates reusable control-plane capabilities into standalone `scheme://` capability packs (such as `tellmesh/urikv`).

<!-- docs:section evidence -->
## Evidence

- Standalone TellMesh repository `tellmesh/urilease` (`bb2d204e52070eec5d9f7431260ac8243e65e3d5`) implements the `lease://` capability pack (`manifest.yaml`, `engine.py`, `store.py`, `handlers.py`, `client.py`, `cli.py`), passing `6/6` tests live with `uri_control.edge.runtime.Runtime` and importing `25/25` real `.subactor/leases/*.json` files from `semcod/gitev` (`active_leases: 0`, `skipped: []`).
- Thin adapter `gitev.lease_mesh.TellMeshLeaseClient` (`semcod/gitev#26@c42247398160cd1a9325dcccffae279e9ba50bcd`) passes `5/5` live cross-repo integration tests with `tellmesh/urilease` + `uri_control`, while preserving offline standalone CI parity (`352` passed in `.venv`, `350` passed in system `/usr/bin/python3` without `tellmesh/urilease` installed).

<!-- docs:section alternatives -->
## Alternatives

1. Keep change-lease storage and HTTP serving embedded inside `semcod/gitev` modules — rejected because lease orchestration belongs in TellMesh's control plane and would couple unrelated repositories to `semcod/gitev`.
2. Require `tellmesh/urilease` as a mandatory install-time dependency in `semcod/gitev/pyproject.toml` — rejected because offline OneDev runners qualify `semcod/gitev` in isolation without sibling TellMesh packages.

<!-- docs:section decision -->
## Decision

1. Extract the authoritative `wellmanifest.change-lease/v1` state machine, SQLite `BEGIN IMMEDIATE` storage (`0o600`), idempotent CAS transitions, retired merged-branch deletion check, and bidirectional `.subactor/leases/*.json` projection sync into dedicated repository `tellmesh/urilease` exposing `lease://` over TellMesh `uricontrol` (`POST /uri/call`, `GET /health`, `GET /uri/routes`).
2. Integrate `semcod/gitev` through the thin pure-stdlib adapter `semcod/gitev/gitev/lease_mesh.py` (`TellMeshLeaseClient`), which validates `lease://` URIs, restricts HTTP calls to loopback endpoints (`127.0.0.1` / `localhost` / `::1`) without redirects, optionally delegates to an in-process `uri_control` `Runtime` or local `urilease` store, and fails closed (`tellmesh_lease_provider_unavailable`) when unconfigured.
3. Enforce strict authority separation: both `tellmesh/urilease` and `gitev.lease_mesh` maintain `publication_authorized: false` and never hold PR review or merge authority.

<!-- docs:section consequences -->
## Consequences

- `semcod/gitev` gains TellMesh `lease://` integration without breaking offline single-repo CI or adding external runtime dependencies.
- Multi-repo lease settlement and retired merged-branch deletion verification (`operation="delete"`) are reusable across any repository managed through TellMesh `uricontrol` / `urisys`.
- Existing `.githooks/pre-push` and `.governance/change_lease_check.py` remain authoritative local git hooks until `wellmanifest/new-project` upstream consumes `urilease` or patches `check_writer` argument pre-checks.

<!-- docs:section validation -->
## Validation

- Verified `wellmanifest/docs` `check.py --complete` against prepared plan receipt, `./project/governance-check.sh --base main` (`GOV-PASS`), and `wellman check --json` (`valid: true, error_count: 0`) inside `ticket-027`.
- Cross-referenced `tellmesh/urilease` (`make check` and live `uri_control` integration) and `semcod/gitev#26` (`make check` in `.venv` and `/usr/bin/python3`).

<!-- docs:section supersedes -->
## Supersedes

- None (`wellmanifest.docs/document/v1` initial decision record).
