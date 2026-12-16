---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "native-runtime-qualification",
  "kind": "analysis",
  "version": 4,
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
    "receipt:d1-qwen-docker-20261216/sha256:2199a1598f05a53de14fbb4f8caf02efa1fbbb006106608be99a5f65824fea2f",
    "receipt:d1-2b-repair-20261216/sha256:9d0eab4c951324f24fd3d2cc2f4474aac81baa0d7245a11a8502137b8b158686",
    "receipt:qualify-committed-73b808b/sha256:a0a14187b237a08f44196134ea50451ddee04832d71ada37ea04b7fae97623d9",
    "receipt:ollama-check-a3e251f-20261216/sha256:0b47aed2fcc43fc3311e696430a6427cf806bce385de1d5f35ff2619349c1d8e"
  ]
}
---

# Native GitEv repair with d1:2b and qwen3.5:4b

**GitEv repaired three controlled import regressions in copies of its own
source code.** D1 selected Qwen in all three cases. After each repair the
same 15 tests passed in Docker. The original source trees stayed intact.

<!-- docs:section question -->
## Question

Can GitEv use `d1:2b` to select `qwen3.5:4b` and repair a regression locally?

<!-- docs:section scope -->
## Scope

The 2026-12-16 run used GitEv `73b808b` and the loopback proxy on port 11434.
[PR #42](https://github.com/semcod/gitev/pull/42) contains that code. Its
later commit `2636ed8` only updates the ticket. Earlier results cover
`a3e251f` and the architecture changes in PR #41. This report covers local
review and isolated execution. It does not certify production deployment.

<!-- docs:section method -->
## Method

1. Scan GitEv history with `--since 2026-12-15T21:00:00Z --model d1:2b --decision-limit 1`.
   Inspect both `report.json` and `decisions.json`.
2. Run `scripts/ollama_qualify.py` with the checkout's GitEv and UriOps packages,
   `--port 11434` and a fresh `--out` path. Compare catalog entries before and
   after the live decision and arithmetic patch.
3. Use `multi_repo.prepare` to copy the GitEv and UriOps components. Change
   one import in the GitEv candidate. Call `model_repair.repair` with its
   built-in selector and generator. Use `sensors.snapshot` with a runner
   selecting the existing advisor, typed patch, learning and experience
   unittest modules. Confirm that the baseline passes and the changed copy
   fails with the intended import error.
4. Require the exact expected replacement before running the repaired code.
   Re-run the same tests and verify the source and baseline inventories.
   Use an unprivileged container with no network, read-only mounts, no Linux
   capabilities, one CPU and 512 MiB of memory. The image was
   `python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`.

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
| Earlier synthetic import repair | The built-in selector produced the expected split in 46.80 s. This check only inspected the syntax tree |

Each Docker case used one completed D1 request and one completed Qwen request.
Times include setup, the baseline, the failing candidate, inference and retesting.

| GitEv file | Injected fault | Before repair | After repair | Time |
| --- | --- | --- | --- | --- |
| `advisor.py` | Imported `rank` from the wrong module | Import error | 15 passed | 14.55 s |
| `typed_patch.py` | Imported `digest_bytes as digest` from the wrong module | Import error | 15 passed | 15.62 s |
| `learning.py` | Grouped `rank` with `Events` from another module | Import error | 15 passed | 20.79 s |

The full GitEv, UriOps and script suites passed **465 tests and 8 subtests**
with zero skips. The run used local TellMesh packages, PyYAML 6.0.5 and
LibCST 1.9.0. The first combined run exposed Git discovering the parent
checkout in a temporary directory. Setting Git's discovery ceiling at the test
workspace boundary restored the intended empty-directory test.

Across 49 samples taken approximately once per second, the host used
23,303–26,129 MiB of RAM and 5,457–5,700 MiB of GPU memory. These totals
include other processes.

<!-- docs:section facts -->
## Facts

The original selector required `d1:3b`. Its chat request failed and its fallback
sent `context` where System One required `state`. PR #41 introduced native D1
architecture decisions. Ticket 043 reuses that transport for repair selection.
It sends one closed choice to `/v1/systemone` after checking the regression and
registry. A `STOP` response blocks generation. Each Qwen stream frame must name
the requested model.

The catalog and live response identified `d1:2b`. The catalog omitted its
digest. The running server mapped the same inode as the local D1 GGUF file.
Its SHA-256 matched the [URTLog benchmark](https://github.com/uritime/urtlog/blob/e1edfe37f731009992285d88640649f96794a971/docs/analysis/uribus-d1-model-benchmark-2026-12-16.report.json).

| Model | Identifier | Source |
| --- | --- | --- |
| `d1:2b` | `073313d92b53b0ac8193db6e906cb3c78a98183d244b15b7b8f5426115c6738c` | SHA-256 of local weights |
| `qwen3.5:4b` | `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04` | Stable catalog digest |

A temporary test key signed a one-use execution grant bound to the current
profile. The verifier accepted the grant once, rejected a replay and refused
a policy naming `d1:3b`. The repository contained no production grant to
replace.

<!-- docs:section hypotheses -->
## Hypotheses

The registry-derived replacement may have helped Qwen split the imports
correctly. In the earlier direct prompt it moved both names. Other differences
between the prompts prevent attributing the result to one change.

<!-- docs:section limitations -->
## Limitations

The three cases cover deliberately introduced import errors, with the
affected file supplied to GitEv. The harness rejected unexpected edits before
execution. Broader bug classes, unattended deployment and sustained load
remain untested. The qualification command still returns `review_only`.

<!-- docs:section recommendations -->
## Recommendations

Use `--model d1:2b` for architecture decisions. The default repair profile
selects `qwen3.5:4b` for generation. Check the decision status even when the
CLI exits successfully. Regenerate and sign any repair policy bound to
`d1:3b` before using it with this version. Old profiles fail validation.
