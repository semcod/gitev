---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "runtime-execution-report",
  "kind": "analysis",
  "version": 1,
  "title": "Full runtime execution, qualification, and conformance audit on semcod/gitev main (4ba6bf7)",
  "status": "accepted",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-15",
  "review_after": "2027-03-15",
  "source_revision": "4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c",
  "affected_repositories": [
    "semcod/gitev"
  ],
  "evidence": [
    "repo://semcod/gitev/docs/information/runtime-specification.md",
    "receipt:gitev:run-4ba6bf7:summary:sha256:5b2fe08265aa4ae05f07aacbce316399fa1bbffa3959dd49332b9fcede1b619c",
    "artifact://gitev/execution-run-4ba6bf7/logs/execution.jsonl/sha256:aa5c4aad5587db7501aaf6e955a12062d5801713079c383208845a99b9dc1391",
    "receipt:gitev:run-4ba6bf7:qualify:sha256:8972b0b39c3352dfb7e69ff866fb770d526262da0621c5906527833bd60bfc31"
  ]
}
---

# Analiza: Full runtime execution, qualification, and conformance audit on semcod/gitev main (4ba6bf7)

<!-- docs:section question -->
## Question

Which subsystems of `semcod/gitev` at `main` commit `4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c` execute cleanly end-to-end on this host after merging RC1–RC6 deliverables, what exact failures or host blockers prevent full production qualification, and do execution logs, documentation, and report manifests satisfy `wellmanifest/docs`, `wellmanifest/logs`, and `wellmanifest/report`?

<!-- docs:section scope -->
## Scope

Full-repository execution audit of `semcod/gitev` on `4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c` spanning:
- Full regression suites under both `.venv` (Python 3.12.13) and clean system `/usr/bin/python3` (Python 3.13, offline OneDev parity);
- Workspace qualification harness (`scripts/qualify.py`, `scripts/dependency_audit.py`);
- Live runtime execution of Docker isolation (`container_runtime`), `gitev.runtime_launcher` (`init`/`doctor`/`discover`/`plan`/`status`), and `scripts/demo.py --prepare-only`;
- Functional verification of RC5.4 snapshot consistency, RC5.5 `model_authorization` profile enforcement, and RC5.6 `release_evidence.review_authenticated`;
- Live probes returning explicit host blockers (`scripts/python_supply.py`, `scripts/isolation_probe.py`, `scripts/podman_qualify.py`, `scripts/ollama_qualify.py`);
- Canonical hash-chained `wellmanifest.logs/event/v1` log generation and conformance verification.

<!-- docs:section method -->
## Method

1. Retired prior merged worktrees (`ticket-019`, `ticket-020`) and executed all checks directly against clean `main` (`4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c`), storing operational artifacts strictly inside ignored `.subactor/recovery/execution-run-4ba6bf7/`.
2. Executed `make check` under `.venv` and bare `/usr/bin/python3`, followed by `scripts/qualify.py` across `semcod/gitev`, `semcod/uriops`, and `wellmanifest/refactoring`.
3. Executed hardened sandbox container smoke via `gitev.container_runtime.execute` with digest-pinned `node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293` (`--pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --user=65534:65534`), plus `scripts/demo.py --engine docker --prepare-only`.
4. Executed live `gitev.runtime_launcher` subcommands (`init`, `doctor`, `discover`, `plan`, `status`) against a synthetic two-repo Git workspace using `wellmanifest/refactoring/compiler.py`.
5. Exercised RC5.4 `multi_repo.prepare` + `rollback`, RC5.5 `LocalPolicy` + `validate_profile` + `execution_authorization.binding`, and RC5.6 `review_authenticated` (valid, replay, tampered, non-bytes) + RC5.7 `scripts/python_supply.py` + `scripts/isolation_probe.py` + `scripts/podman_qualify.py` + `scripts/ollama_qualify.py`.
6. Computed SHA-256 digests of all 12 raw artifacts into `summary.json` and generated a 4-event hash-chained `logs/execution.jsonl` stream validated by `/home/tom/github/wellmanifest/logs`.

<!-- docs:section evidence -->
## Evidence

All raw artifacts reside in ignored `.subactor/recovery/execution-run-4ba6bf7/`:
- Consolidated execution summary: `summary.json` (`sha256: 5b2fe08265aa4ae05f07aacbce316399fa1bbffa3959dd49332b9fcede1b619c`).
- Validated `wellmanifest.logs/event/v1` hash-chained JSONL stream (`4` events, `previousHash`/`eventHash` verified, `rawOutputIncluded: false`, `secretMaterialIncluded: false`): `logs/execution.jsonl` (`sha256: aa5c4aad5587db7501aaf6e955a12062d5801713079c383208845a99b9dc1391`).
- `.venv` `make check` (`sha256: 08b639eb...`): `gitev` **343 passed, 8 subtests passed**; `uriops` **31 passed, 1 skipped**; `test-scripts` (8 files) **28 passed** (`0 failed`).
- System `/usr/bin/python3` `make check` (`sha256: 79267003...`): `gitev` **341 passed, 2 skipped**; `uriops` **32 passed**; `test-scripts` (8 files) **28 passed** (`0 failed`).
- `scripts/qualify.py` (`qualify/report.json`, `sha256: 8972b0b3...`): `gitev`, `recipe_e2e_fixture`, `uriops`, and `refactoring` all `PASS`; `podman` `BLOCKED` (`cli_present: false`); `docker`/`ollama`/`nvidia-smi` `UNVERIFIED`.
- `docker-smoke.json` (`sha256: a0bdbe5e...`): `probe('docker')` `ready: true`; hardened run completed in `1043.8 ms` observing `{"readonly": 1, "uid": 65534, "ifaces": "lo,", "capeff": "0000000000000000", "nnp": "1"}`.
- `launcher-smoke.json` (`sha256: e6754cc5...`): `init`, `doctor` (`container.ready: true`, `git: true`, `gpu_cli: true`), `discover` (epoch `d14bfafa...`), `plan` (`status: review_only`, refactoring DSL generated cleanly for `new.py`), and `status` (`status: preview`) all exited `0`. Note: `doctor` reported `ollama_cli: false` under restricted `PATH=/usr/bin:/bin`, whereas `/usr/local/bin/ollama` is present in standard PATH.
- `rc54-rc56-smoke.json` (`sha256: ce2e3c0f...`): `rc54` (`baseline_ok: true`, `rollback_ok: true`), `rc55` (`missing_profile_blocked: true`, `mutated_profile_blocked: true`, `binding_sha256: ac77141c...`), `rc56` (`valid: review_only`, `replay: blocked`, `tampered: blocked`, `bad_type: blocked`).
- `python-supply.json` (`sha256: c8bb75d8...`, exit `1`): CycloneDX 1.5 SBOM enumerated `18` installed distributions and `18` dependency edges with `0` base-requirement findings, `status: blocked`, `vulnerability_verified: false`, `license_verified: false`.
- `podman-qualify.json` (`sha256: 27f8ce15...`, exit `1`): `status: blocked` (`checks.engine: false`).
- `ollama-qualify.json` (`sha256: b770dfe7...`, exit `1`): `/api/tags` discovered `d1:3b` (`8c2d9dda...`) while `qwen3:4b` and `qwen3:8b` are `null`, returning `status: blocked`.
- `isolation-probe.json` (`sha256: 4a4b919b...`, exit `1`): all 6 host OS checks false (`distinct_nonroot_uids: false`, `/var/lib/gitev` unprovisioned) -> `status: blocked`.
- `governance-baseline.json` (`sha256: 4d5d0838...`): `./project/governance-check.sh` -> `GOV-PASS: passed (0 errors, 0 warnings)`; `wellman check --json` -> `valid: true, error_count: 0` (local host warning `GOV-SECRET-PATTERN-003`).

<!-- docs:section facts -->
## Facts

1. All 402+ `.venv` unit/integration checks (`343 + 31 + 28`) and 401 bare `/usr/bin/python3` checks (`341 + 32 + 28`) plus `refactoring` unittest discovery pass cleanly on `main` (`4ba6bf7`) with zero modifications or workarounds.
2. Core runtime isolation controls (Docker hardened sandbox execution, four-state snapshot rollback, RC5.4 copy/inventory drift detection, RC5.5 fixed `model_profile` binding enforcement, RC5.6 HMAC + nonce replay release-evidence gate, and `runtime_launcher` proposal workflow) operate deterministically and fail closed on tampering.
3. Host-level qualification gates remain genuinely blocked on this workstation: Podman CLI is absent, OS privilege-separated accounts (`/var/lib/gitev`, `gitev-*` UIDs) are not provisioned, Ollama lacks `qwen3:4b`/`qwen3:8b` and its `d1:3b` model build does not support `/api/chat`, and CVE/SPDX/wheelhouse validation is not yet executed automatically against external feeds.
4. `wellmanifest/logs/v1` validation passed cleanly on the generated hash-chained execution log stream.

<!-- docs:section hypotheses -->
## Hypotheses

- Because `gitev/runtime_launcher.py` exposes `main()` via `console_scripts` (`gitev-runtime`) without an `if __name__ == '__main__':` guard, direct invocation via `python -m gitev.runtime_launcher` exits silently with code `0`; adding a `__main__` guard in a future `application` ticket would make both invocation forms behave identically.

<!-- docs:section limitations -->
## Limitations

- This report evaluates commit `4ba6bf7456f24f97b07d6a9c101cc6ea7db3152c` on a single Linux developer host where rootless Podman, dedicated `gitev-*` UIDs, `/opt/gitev` broker deployment, URTLog/URIBus daemons, and digest-pinned Python container images are absent.
- Assessment status in the accompanying `wellmanifest.report/manifest/v1` sidecar is `failed` with `publication_verified: false` and `authority: "none"` because production qualification gates (`podman-qualify`, `ollama-qualify`, `rc51-isolation-probe`, `rc57-python-supply`) exited non-zero as designed.

<!-- docs:section recommendations -->
## Recommendations

1. Keep production publication blocked (`production_ready: false`) until all 4 host blockers (`podman` or approved Python Docker image, `qwen3:4b`/`qwen3:8b` + decision endpoint alignment, Linux `gitev-*` accounts + systemd broker, and authenticated CVE/SPDX feeds) pass natively.
2. Add `if __name__ == '__main__': raise SystemExit(main())` to `semcod/gitev/gitev/runtime_launcher.py` and keep `PATH` normalization explicit in diagnostic invocations.
3. Adopt `.subactor/recovery/.../logs/*.jsonl` streaming (`wellmanifest.logs/event/v1`) inside future CI/qualification runners for replayable audit trails.
