---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "runtime-specification",
  "kind": "information",
  "version": 2,
  "title": "GitEv v1.0 runtime architecture, security boundary, and CLI specification",
  "status": "accepted",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-16",
  "review_after": "2027-03-15",
  "source_revision": "f89dc8f6a41127f463935b69bc13cd2f8475885f",
  "affected_repositories": [
    "semcod/gitev"
  ],
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/pyproject.toml",
    "repo://semcod/gitev/semcod/uriops/pyproject.toml",
    "repo://semcod/gitev/Makefile",
    "repo://semcod/gitev/deploy/systemd/gitev-auth.service",
    "repo://semcod/gitev/semcod/gitev/gitev/model_authorization.py",
    "repo://semcod/gitev/semcod/gitev/gitev/execution_authorization.py",
    "receipt:gitev:run-4ba6bf7:4"
  ]
}
---

# Informacja: GitEv v1.0 runtime architecture, security boundary, and CLI specification

<!-- docs:section purpose -->
## Purpose

Defines the implemented architecture, trust boundaries, operational interfaces, release-gate contracts, and stable error codes of `semcod/gitev` at revision `4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c` (covering RC1 through RC6 preview/implementation layers) in accordance with `wellmanifest/docs` and `wellmanifest/logs`.

<!-- docs:section scope -->
## Scope

This specification covers:
- Core workspace packages: `semcod/gitev` (`gitev`), `semcod/uriops` (`uriops`), and `wellmanifest/refactoring` compiler;
- Operational scripts under `scripts/*.py`, `scripts/install.sh`, and `Makefile` automation targets;
- OS service provisioning definitions under `deploy/systemd/`;
- Canonical documentation (`docs/`) and adopter error catalog (`errors/catalog.json`, `errors/codes/GITEV-*.md`).

Out of scope: automated remote GitHub publication, autonomous production deployment, external OSV/PyPI artifact mirroring, and unimplemented OS-enforced Btrfs snapshots.

<!-- docs:section evidence -->
## Evidence

- Source packages inspected and executed at `main` commit `4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c`.
- Packaging declarations: `semcod/gitev/pyproject.toml` (Python `>=3.11`, optional `[graph,property,contracts,animation]` extras) and `semcod/uriops/pyproject.toml`.
- Hardened execution & policy modules audited in source: `multi_repo.py`, `four_state.py`, `executor_policy.py`, `execution_authorization.py`, `sandbox_transaction.py`, `grant_files.py`, `authorization_broker.py`, `central_authority.py`, `model_authorization.py`, `release_evidence.py`, `recipe_execute.py`, `runtime_launcher.py`, `session_orchestrator.py`, `container_runtime.py`, and `ollama_runtime.py`.
- Cross-checked against live execution summary `.subactor/recovery/execution-run-4ba6bf7/summary.json` (SHA-256 `5b2fe08265aa4ae05f07aacbce316399fa1bbffa3959dd49332b9fcede1b619c`).

<!-- docs:section content -->
## Content

### 1. Workspace Topology and Package Responsibilities

| Component | Path | Responsibility | Runtime Dependencies |
| --- | --- | --- | --- |
| Graph & refactoring runtime | `semcod/gitev/gitev/` | Four-state sandbox execution, convergence metrics (stdlib iterative Tarjan SCC), operator grants, broker, model profile, release evidence gate | Python `>=3.11`, `packaging`, stdlib |
| URI / Epoch registry | `semcod/uriops/uriops/` | Repository inventory, deterministic SHA-256 epoch digests, registry refresh and staleness detection | Python `>=3.11`, stdlib |
| Refactoring DSL compiler | `wellmanifest/refactoring/` | Compiles `.refactor` DSL plans (`wellmanifest.refactoring/plan/v1`, `version: 2`) into DAG steps | Python `>=3.11`, stdlib |
| CLI qualification suite | `scripts/*.py` | Host/runtime probes, Podman/Docker smoke, Ollama qualification, Python CycloneDX 1.5 inventory, production gate collector | Python `>=3.11`, `packaging`, Docker/Podman/Ollama CLI |
| Service templates | `deploy/systemd/` | `gitev-auth.service`, `gitev.conf.sysusers`, `gitev.conf.tmpfiles` (`gitev-{operator,executor,model,sensor}`) | Linux systemd |

### 2. Four-State Execution Model and Snapshot Consistency (RC1–RC5.4)

1. `multi_repo.prepare(projects, out)` materializes isolated workspace trees (`baseline/<org>/<repo>` and `candidate/<org>/<repo>`) and verifies source-vs-copy inventory (`copy drift` aborts).
2. `recipe_execute.execute(...)` requires explicit `authorization_check` callback and `LocalPolicy`. Immediately after `multi_repo.prepare(...)`, RC5.4 re-invokes `authorization_check()` and asserts `inventory(original) == inventory(baseline) == inventory(candidate)` before running any DAG step.
3. On test regression or verification failure, `multi_repo.rollback(out)` restores `candidate` from `baseline`; source originals remain untouched.
4. `container_runtime.execute(...)` enforces `--pull=never`, `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, UID/GID `65534:65534`, and UUID container cleanup on timeout.

### 3. Cryptographic Authorization and Isolation Boundaries (RC3.1–RC5.3)

- **Grant Binding & Nonce Consumption**: `execution_authorization.binding(...)` computes a canonical SHA-256 over plan, project inventories, policy (including `model_profile` when present), digest-pinned image (`@sha256:[0-9a-f]{64}`), test suite hash, project roots, and container engine. `authorize(...)` verifies HMAC signatures (`mesh_auth`) and consumes the 64-hex nonce atomically in `grants.sqlite`.
- **Ledger & Lock Hardening (RC4.3 / RC5)**: `grant_files.py` and `sandbox_transaction.py` enforce `O_NOFOLLOW`, UID ownership, regular-file checks, `st_nlink == 1` (rejecting hardlinks), mode `0600` on locks, trust files, and `grants.sqlite*` WAL/SHM/journal sidecars, and disallow state overlap with `projects`, `suite`, or `out`.
- **Linux Privilege Separation Preview (RC5.1–RC5.3)**:
  - `gitev.authorization_broker` exposes an `AF_UNIX` line-delimited JSON verifier (`/run/gitev-auth/broker.sock`) checked via `SO_PEERCRED` against `--allowed-uid` (`gitev-executor`).
  - `gitev.central_authority.execute_central(...)` verifies `os.getuid() == gitev-executor` UID, enforces `engine == 'podman'`, validates `broker_uid == gitev-operator` UID on `SO_PEERCRED`, and rejects local trust files when `gitev-runtime start --central` is selected.
- **URTLog Delivery Ledger (RC3.5)**: `learning_receipt.observe_execution(...)` records delivery intent in per-session `learning-delivery.sqlite` before calling URTLog, preventing silent duplicate retries on uncertain transport errors.

### 4. Authorizing a local model repair

For a plan with a `refactor.model_repair` step, set the `model_profile`
field in `executor-policy.json` to the following object. Omit the field for
a plan without that step.

```json
{
  "endpoint": "http://127.0.0.1:11434",
  "decision": "d1:2b",
  "generators": ["qwen3.5:4b"],
  "decision_tokens": 128,
  "generation_tokens": 2048,
  "decision_timeout": 90,
  "generation_timeout": 120,
  "attempts": 1
}
```

D1 selects a strategy through `/v1/systemone`. A `STOP` response blocks
generation. Qwen proposes a patch over `/api/chat`. GitEv checks its target
hash and syntax, then reruns the configured tests on the candidate. A failed
candidate triggers rollback. Neither model can authorize publication.

The alternate supported profile replaces the generator list with
`["qwen3:4b", "qwen3:8b"]` and keeps every other field unchanged.
`model_authorization.validate_profile` checks the entire profile.

When migrating from a D1 3B policy, first validate the new policy and plan.
Recompute the binding with `execution_authorization.binding` for the intended
projects, image, test suite, roots and engine. Obtain a fresh signed execution
grant from the authorized issuer. A grant covers the complete policy, and
its nonce can be consumed only once. Editing the policy invalidates the old
grant. See the [local qualification report](../analysis/native-runtime-qualification.md)
for the scope of the Docker checks.

### 5. Authenticated Release Evidence Gate & Supply Chain (RC5.6–RC6)

- **`release_evidence.review_authenticated(...)` (RC5.6)**: validates `isinstance(manifest, bytes)` and `isinstance(challenge, dict)`, checks manifest SHA-256 against `expected_digest` and `challenge['source_sha256']`, requires `schema == 'gitev.release-manifest.v1'`, checks all 12 `release_gate.REQUIRED` checks (`gitev`, `recipe_e2e_fixture`, `uriops`, `refactoring`, `native_container`, `native_d1`, `native_qwen3`, `native_urtlog`, `native_uribus`, `policy_enforcement`, `supply_chain`, `epoch_binding`) with `status == 'PASS'`, `manifest_sha256`, and `registry_epoch`, verifies HMAC envelopes + sensor scopes, and consumes the challenge nonce once in SQLite. Passing yields `status = 'review_only'`, `production_ready = False`, `publication_authorized = False`.
- **`scripts/python_supply.py` (RC5.7)**: inventories active Python distributions into CycloneDX 1.5 JSON (`gitev.python-supply.v1`), verifies base requirements (ignoring inactive extra markers), attaches `dependency_audit.audit(...)`, and exits `1` (`status = 'blocked'`) because CVE/SPDX/wheel integrity remain external gates.
- **`scripts/production_qualify.py` (RC6)**: orchestrates `isolation_probe`, `python_supply`, `native_qualify`, and optional `qualify.py` + `pytest scripts` in isolated process groups outside the workspace root, hash-summing generated artifacts into `gitev.production-qualification.v1` (`status = 'blocked'`, `production_ready = False`).

### 6. CLI Entrypoints and Makefile Interface

- `Makefile` targets (parametrized via `PYTHON ?= python3`):
  - `make check` (`test` + `test-scripts` across `semcod/gitev`, `semcod/uriops`, and all 8 `scripts/test_*.py` suites)
  - `make registry-refresh`, `make graph-refresh`
  - `make demo-prepare`, `make demo`
  - `make qualify-podman`, `make qualify-ollama`, `make qualify-native`, `make qualify-isolation`, `make qualify-supply`, `make qualify-production`, `make demo-autonomous`
- Stable error catalog (`GITEV-*`): `GITEV-CONTAINER-001`, `GITEV-EVIDENCE-001`, `GITEV-OLLAMA-001`, `GITEV-POLICY-001`, `GITEV-SUPPLY-001` defined in `errors/catalog.json` and `errors/codes/`.

<!-- docs:section limitations -->
## Limitations

- All `status = 'review_only'` and `status = 'sandbox_candidate'` outputs explicitly carry `publication_authorized = False` and `production_ready = False`.
- `model_authorization.py` restricts model repair to a single static local profile without cryptographic model-weight digest attestation or VRAM enforcement.
- `multi_repo.prepare` plus pre-execution inventory comparison does not stop concurrent same-UID processes outside lock boundaries or provide Btrfs copy-on-write isolation.
- Automated CVE scanning (`pip-audit`/OSV), SPDX legal review, wheelhouse hash verification, native URTLog/URIBus transport verification, and provisioned multi-UID systemd deployment are not active in CI containers.

<!-- docs:section next_actions -->
## Next actions

1. Provision dedicated Linux `gitev-{operator,executor,model,sensor}` UIDs and rootless Podman on target qualification hosts before starting `gitev-auth.service`.
2. Verify the pinned Python image and the local `d1:2b` and `qwen3.5:4b` endpoints on each target host. Run `make qualify-ollama` with a fresh `OLLAMA_REPORT` path.
3. Wire offline `pip-audit` / OSV reports, SPDX allowlists, and Organism Guard adapters into `release_evidence.review_authenticated(...)`.
