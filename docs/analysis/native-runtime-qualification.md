---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "native-runtime-qualification",
  "kind": "analysis",
  "version": 3,
  "title": "Native GitEv repair with d1:2b and qwen3.5:4b",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-16",
  "review_after": "2027-03-16",
  "source_revision": "73b808b95844921990059e97cecce15dfa1cf2ad",
  "affected_repositories": ["semcod/gitev"],
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/gitev/decision.py",
    "repo://semcod/gitev/semcod/gitev/gitev/ollama_runtime.py",
    "repo://semcod/gitev/semcod/gitev/gitev/model_authorization.py",
    "repo://semcod/gitev/semcod/gitev/gitev/model_repair.py",
    "repo://semcod/gitev/scripts/ollama_qualify.py",
    "repo://semcod/gitev/semcod/gitev/gitev/stream.py",
    "receipt:d1-2b-repair-20261216/sha256:9d0eab4c951324f24fd3d2cc2f4474aac81baa0d7245a11a8502137b8b158686",
    "receipt:qualify-committed-73b808b/sha256:a0a14187b237a08f44196134ea50451ddee04832d71ada37ea04b7fae97623d9",
    "receipt:ollama-check-a3e251f-20261216/sha256:0b47aed2fcc43fc3311e696430a6427cf806bce385de1d5f35ff2619349c1d8e"
  ]
}
---

# Native GitEv repair with d1:2b and qwen3.5:4b

**GitEv repaired a split import without a test adapter on local commit
`73b808b`.** D1 selected Qwen, which produced the expected change in a
disposable copy. The original file stayed intact. The result is `review_only`.

<!-- docs:section question -->
## Question

Can GitEv use `d1:2b` to select `qwen3.5:4b` and repair a regression locally?

<!-- docs:section scope -->
## Scope

The 2026-12-16 checks used the local proxy on port 11434. The tested code is
on ticket 043, based on `18c053b` after PR #41. Ticket 041 holds this report.
The earlier diagnosis is in local commit `627e371` and covers GitEv `a3e251f`.
[Version 1](https://github.com/semcod/gitev/blob/a3e251f2a3d013b48183f65213891becbf7e0cd7/docs/analysis/native-runtime-qualification.md)
records the previous Docker, Podman and `d1:3b` checks.

<!-- docs:section method -->
## Method

1. Scan GitEv history with `--since 2026-12-15T21:00:00Z --model d1:2b --decision-limit 1`.
   Inspect both `report.json` and `decisions.json`.
2. Run `scripts/ollama_qualify.py` with the checkout's GitEv and UriOps packages,
   `--port 11434` and a fresh `--out` path. Compare catalog entries before and
   after the live decision and arithmetic patch.
3. Move only `total` from `old.core` to `new.core` in a disposable copy. Leave
   `count` in place. Call `model_repair.repair` with the built-in selector and
   a synthetic probe that checks imports against function definitions. Compare
   the repaired text and Python syntax tree with the expected split imports.

<!-- docs:section evidence -->
## Evidence

| Check | Observed result |
| --- | --- |
| Preview on `a3e251f` | Docker ready, registry created, no active execution session |
| History on `a3e251f` | Same six commits for both scans. D1 was unavailable despite exit code 0. Qwen proposed `keep` |
| Repair before ticket 043 | The built-in selector blocked generation. A test selector using System One allowed the repair |
| History on the ticket 043 code | Seven commits, no scan errors. D1 proposed `keep` for `model_repair.py` with `authorized=false` |
| Qualification | All six checks passed. D1 selected Qwen in 27.02 s. Qwen corrected `x - 1` to `x + 1` in 11.83 s |
| Qualification repeated on commit `73b808b` | All six checks passed again. D1 took 13.65 s and Qwen took 2.38 s |
| Built-in import repair | `sandbox_repaired` in 46.80 s. One completed call per model. The output matched exactly and the original was unchanged |

The three suites passed **462 tests** (391 GitEv, 31 UriOps and 40 scripts).
Eight subtests passed. Two TellMesh integration tests and one LibCST test
skipped because optional dependencies were unavailable.

<!-- docs:section facts -->
## Facts

The original selector required `d1:3b`. Its chat request failed and its fallback
sent `context` where System One required `state`. PR #41 introduced native D1
architecture decisions. Ticket 043 reuses that transport for repair selection.
It sends one closed choice to `/v1/systemone` after checking the regression and
registry. A `STOP` response blocks generation. Each Qwen stream frame must name
the requested model.

The catalog and live response identified `d1:2b`. The catalog supplied no D1
digest. The Qwen digest stayed
`d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04`.

<!-- docs:section hypotheses -->
## Hypotheses

The registry-derived replacement may have helped Qwen split the imports
correctly. In the earlier direct prompt it moved both names. Other differences
between the prompts prevent attributing the result to one change.

<!-- docs:section limitations -->
## Limitations

The probe checked syntax and imports without executing generated code.
The missing D1 digest leaves the exact weights unverified. These small samples
do not establish production readiness, typical latency or general accuracy.

<!-- docs:section recommendations -->
## Recommendations

Use `--model d1:2b` for architecture decisions. The default repair profile
selects `qwen3.5:4b` for generation. Check the decision status even when the
CLI exits successfully. Regenerate and sign any repair policy bound to
`d1:3b` before using it with this version. Old profiles fail validation.
