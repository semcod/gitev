---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "native-runtime-qualification",
  "kind": "analysis",
  "version": 2,
  "title": "GitEv with d1:2b and qwen3.5:4b on the local runtime",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-16",
  "review_after": "2027-03-16",
  "source_revision": "a3e251f2a3d013b48183f65213891becbf7e0cd7",
  "affected_repositories": ["semcod/gitev"],
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/gitev/decision.py",
    "repo://semcod/gitev/semcod/gitev/gitev/ollama_runtime.py",
    "repo://semcod/gitev/semcod/gitev/gitev/model_authorization.py",
    "repo://semcod/gitev/semcod/gitev/gitev/model_repair.py",
    "repo://semcod/gitev/scripts/ollama_qualify.py",
    "receipt:ollama-check-a3e251f-20261216/sha256:0b47aed2fcc43fc3311e696430a6427cf806bce385de1d5f35ff2619349c1d8e"
  ]
}
---

# GitEv with d1:2b and qwen3.5:4b on the local runtime

**GitEv starts in preview. The built-in repair flow stops before generation.**
Both models responded when a test adapter sent the D1 decision to System One.

<!-- docs:section question -->
## Question

Can GitEv use `d1:2b` to select `qwen3.5:4b` and repair a regression locally?

<!-- docs:section scope -->
## Scope

The 2026-12-16 run covered GitEv `a3e251f` and the local proxy on port 11434.
[Version 1](https://github.com/semcod/gitev/blob/a3e251f2a3d013b48183f65213891becbf7e0cd7/docs/analysis/native-runtime-qualification.md)
preserves the earlier Docker, Podman and `d1:3b` results.

<!-- docs:section method -->
## Method

Run `gitev init`, `doctor`, `discover`, `start` and `status` in preview.
Scan GitEv twice with `--since 2026-12-15T21:00:00Z --decision-limit 1`,
changing only the model and output directory. Compare each `decisions.json`
against the same six commits and byte-identical `report.json` files.

For a separate synthetic test, move only `total` from `old.core` to `new.core`.
Keep `count` in place. Compare stock `model_repair.repair` with the same function
using a test selector that calls `/v1/systemone` with serialized `state`.
Check imports and Python syntax trees against the expected result.

<!-- docs:section evidence -->
## Evidence

| Check | Observed result |
| --- | --- |
| Preview | Docker ready, registry created, no active execution session |
| History scan with D1 | CLI exited 0, decision unavailable, HTTP 502 wrapping upstream 404 |
| History scan with Qwen | CLI exited 0, advisory decision `keep` for `model_repair.py` |
| System One via llama.cpp | D1 chose Qwen for the regression and `STOP` for passing tests |
| Qwen arithmetic patch | Exact change from `x - 1` to `x + 1` |
| Plain import prompt | Valid syntax, wrong result. Qwen moved both names |
| Stock repair | Blocked at model selection |
| Repair with test selector | `sandbox_repaired` in 5.36 s. GitEv supplied the replacement and Qwen split both imports correctly |

The three suites passed 436 tests (374 GitEv, 31 UriOps, 31 scripts).
Two TellMesh checks and one LibCST check skipped due to missing dependencies.

<!-- docs:section facts -->
## Facts

The [selector](../../semcod/gitev/gitev/ollama_runtime.py) and
[profiles](../../semcod/gitev/gitev/model_authorization.py) require `d1:3b`.
Explicit selection of `d1:2b` returned `INVALID_MODEL_CONFIGURATION`.
The chat route could not find D1. Replaying the fallback payload with
`context` returned HTTP 400 because System One required `state`.
[Qualification](../../scripts/ollama_qualify.py) stopped at discovery.
It requires `d1:3b`, `qwen3:4b` and `qwen3:8b`. The catalog lists
`d1:2b` without a digest.

<!-- docs:section hypotheses -->
## Hypotheses

The explicit replacement derived from the registry may explain why the guided
import repair succeeded. The two prompts differed in several ways.

<!-- docs:section limitations -->
## Limitations

The adapter was temporary. The checks inspected generated code without running
it. This sample establishes neither production readiness nor general accuracy.

<!-- docs:section recommendations -->
## Recommendations

Add a supported D1 profile and test the native System One request with both
regression and abstention cases. Verify model identity for the active backend.
Check decision status in automation even when the CLI exits successfully.
