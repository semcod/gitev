---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "native-runtime-qualification",
  "kind": "analysis",
  "version": 1,
  "title": "Native Docker, Podman, and Ollama runtime qualification on semcod/gitev main",
  "status": "accepted",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-15",
  "review_after": "2027-03-15",
  "source_revision": "a253ea0c29dca66a5e1ab7ffd98fabe4bfc7dfcf",
  "affected_repositories": [
    "semcod/gitev"
  ],
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/gitev/container_runtime.py",
    "repo://semcod/gitev/semcod/gitev/gitev/ollama_runtime.py",
    "repo://semcod/gitev/scripts/podman_qualify.py",
    "repo://semcod/gitev/scripts/demo.py",
    "receipt:native-qual-20261215T094636Z/sha256:ab3822be1e3e98fd6909333e883e8828fd016a1264f08a1565f9f9d3611d9efc"
  ]
}
---

# Analiza: Native Docker, Podman, and Ollama runtime qualification on semcod/gitev main

<!-- docs:section question -->
## Question

To what extent can `semcod/gitev` container isolation and local Ollama advisory runtime controls execute natively on the current host against `main` (`a253ea0c29dca66a5e1ab7ffd98fabe4bfc7dfcf`), and which exact runtime gaps or host blockers remain?

<!-- docs:section scope -->
## Scope

Repository `semcod/gitev` at revision `a253ea0c29dca66a5e1ab7ffd98fabe4bfc7dfcf`, covering:
- `gitev.container_runtime.probe()` and `gitev.container_runtime.execute()` against local Docker (`29.1.3`) and Podman,
- `scripts/demo.py --engine docker --prepare-only` and `scripts/podman_qualify.py` without pulling external images (`--pull=never`),
- `gitev.ollama_runtime.select()` against the host Ollama HTTP API (`http://127.0.0.1:11434`) and locally installed models.

<!-- docs:section method -->
## Method

1. Probed `docker` and `podman` readiness via `gitev.container_runtime.probe()`.
2. Inspected locally cached `@sha256:`-pinned Docker images for Python availability without pulling external images (`--pull=never`).
3. Executed a bounded hardened smoke container through `gitev.container_runtime.execute()` (`--pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --user=65534:65534 --cpus=1 --memory=512m --pids-limit=128`) using locally cached `node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293`.
4. Executed `scripts/demo.py --engine docker --prepare-only` and `scripts/podman_qualify.py`.
5. Queried `http://127.0.0.1:11434/api/tags`, executed `ollama list`, invoked `gitev.ollama_runtime.select()` live with valid `gitev.advisor.STRATEGIES` and `model="d1:3b"`, tested raw HTTP `POST /api/chat` with `d1:3b`, and verified fail-closed handling for `budget=0`, `model="qwen3:4b"`, and non-regression evidence.

<!-- docs:section evidence -->
## Evidence

- Consolidated local qualification receipt stored in ignored recovery path `.subactor/recovery/native-qual-20261215T094636Z/report.json` (SHA-256: `ab3822be1e3e98fd6909333e883e8828fd016a1264f08a1565f9f9d3611d9efc`).
- `probe('docker')`: `{"engine": "docker", "ready": true, "reason": "ok"}`.
- `probe('podman')`: `{"engine": "podman", "ready": false, "reason": "cli_missing"}`; `scripts/podman_qualify.py` returned exit code `1` with `"status": "blocked"` and `"checks": {"engine": false}`.
- Hardened Docker execution via `gitev.container_runtime.execute()` completed in `1235.2 ms` with observed sandbox properties `{"readonly": 1, "uid": 65534, "ifaces": "lo,", "capeff": "0000000000000000", "nnp": "1"}`.
- Local digest-pinned Python check across `20` cached `@sha256:` images found Python (`3.13.5` at `/usr/bin/python3`) only in `kicad/kicad:10.0.5@sha256:182c8005cb775a2c448a4c18681d489f1ff472a761885eba3e08b07e3c0564de`, where `--entrypoint python` fails (`exit 127`, binary named `python3` rather than `python`); no dedicated digest-pinned `python:*@sha256:...` image is cached locally.
- `scripts/demo.py --engine docker --image node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293 --prepare-only` returned exit code `0` (`plan.json` and `policy.json` generated without issuing execution grants).
- `http://127.0.0.1:11434/api/tags` returned `HTTP 200 OK` listing `d1:3b` (`2.7B`, Q8_0, `capabilities: ["decision", "vision"]`), `nomic-embed-text:latest`, `nvidia-coding:9b`, `qwen2.5-coder:3b`, `qwen3-coder:30b`, and Bielik models; `qwen3:4b` is absent.
- `ollama list` CLI exited `1` (`Error: something went wrong, please see the ollama server logs for details`).
- Live `gitev.ollama_runtime.select(..., list(STRATEGIES), port=11434, model="d1:3b", budget=1)` emitted `D1 REQUEST` and returned fail-closed `{"status": "blocked", "reason": "INVALID_EVIDENCE_OR_BACKEND_OR_STALE_REGISTRY", "execution_authorized": false}` in `103.4 ms`.
- Direct HTTP `POST http://127.0.0.1:11434/api/chat` with `model="d1:3b"` returned `HTTP 502` wrapping upstream `http://127.0.0.1:11433` `HTTP 400`: `{"error": "\"d1:3b\" does not support chat"}`.
- Fail-closed guardrails verified natively: `budget=0` -> `BUDGET_REQUIRED`, `model="qwen3:4b"` -> `INVALID_MODEL_CONFIGURATION`, non-regression evidence -> `NO_ELIGIBLE_REGRESSION`.

<!-- docs:section facts -->
## Facts

1. Native Docker daemon probing and hardened container sandbox flags (`--pull=never`, `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, UID `65534`, loopback-only netns) pass on this host through `gitev.container_runtime.execute()`.
2. Full disposable Python refactoring execution (`scripts/demo.py` beyond `--prepare-only`) cannot run offline under `--pull=never` yet because the host lacks a digest-pinned `python:*@sha256:...` image with a `python` entrypoint, and Podman is absent on the host.
3. All `gitev.ollama_runtime.select()` safety gates (budget enforcement, model allowlist, regression gating, fail-closed backend error handling) operate as designed against the live endpoint.
4. `d1:3b` on the host Ollama instance (`http://127.0.0.1:11433` behind the local `:11434` proxy) only advertises `["decision", "vision"]` capabilities and explicitly rejects `/api/chat` requests (`HTTP 400`), preventing native advisory completion via `gitev.ollama_runtime.select()` without using a chat-capable model or native decision endpoint.

<!-- docs:section hypotheses -->
## Hypotheses

- Because `gitev.advisor.native_advisor()` targets `oqllm` (`http://127.0.0.1:11437`) for `d1:3b` while `gitev.ollama_runtime.select()` uses `/api/chat` on port `11434` requiring `model == "d1:3b"`, the two modules assume different Ollama model/endpoint builds (chat-enabled `d1:3b` vs decision-only `d1:3b`).

<!-- docs:section limitations -->
## Limitations

- Podman rootless execution (`scripts/podman_qualify.py`) remains blocked until Podman is installed on the host.
- End-to-end Python test execution inside Docker (`scripts/demo.py` live execution without `--prepare-only`) remains blocked until an approved digest-pinned `python` image is loaded locally or entrypoints support `python3`.
- Native `d1:3b` advisory inference through `gitev.ollama_runtime.select()` remains blocked on the host until Ollama serves a `/api/chat`-capable `d1:3b` build or runtime/endpoint selection is aligned in a follow-up ticket.

<!-- docs:section recommendations -->
## Recommendations

1. Preload an approved digest-pinned `python:3.12-alpine@sha256:...` (or `python:3.13-slim@sha256:...`) image onto the qualification host so `scripts/demo.py --engine docker` and container qualification suites can execute Python workloads under `--pull=never`.
2. Decide in a dedicated application ticket whether `gitev.ollama_runtime.select()` should target the local `/api/generate` / `oqllm` decision endpoint for capability-`["decision"]` `d1:3b` builds or allow an approved local chat-capable model.
3. Install rootless Podman on hosts expected to pass `scripts/podman_qualify.py`.
