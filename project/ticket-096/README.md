# Ticket 096: Prepare repeatable synthetic SLM matrix and Qwen 4B baseline

- **ID**: ticket-096
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under PLF-049 (GitHub #98, parent PLF-047).
Version the permitted 5-function synthetic SLM refactoring matrix, behavioral oracle,
isolated container comparison cases, deterministic extraction fixture, and Sorust
co-change runtime parity check under `semcod/gitev/examples/slm-model-matrix/`.
Implement `semcod/gitev/gitev/slm/benchmark.py` and `semcod/gitev/tests/test_slm_benchmark.py`
reusing GitEv's normal bounded workflow (`plan`, `run`, `preview`, `stage`, `extract`,
`container_effects.compare`, and `refactor_kernels`). Execute current `qwen3.5:4b`
against the versioned matrix in isolated Docker containers and publish the sanitized
baseline evidence artifact (`semcod/gitev/docs/slm-model-matrix-qwen35-4b.report.json`)
while preserving prior pilot artifacts and avoiding application-source transfer.

## Acceptance criteria

- [x] AC-01: Record versioned permitted synthetic cases, input/output expectations and exact GitEv/runtime revisions; isolate the cases and report actual behavior comparison.
- [x] AC-02: Execute current `qwen3.5:4b` through the normal bounded workflow, record deterministic normalizations, passing/failing results and elapsed time with no invented successes.
- [x] AC-03: Deliver reproducible fixture/matrix evidence for `PLF-047`. Preserve previous pilot evidence and avoid application-source transfer.

## Verification and use

- Versioned matrix `semcod/gitev/examples/slm-model-matrix/matrix.json` (`matrix_sha256: 5ada07411928028479f30c66e95754accb5f6a994c7d0f9ddfd68fb529e66d9d`) preserves byte-for-byte `pilot/logic.py` (`c56dfc60...`) and `pilot/test_examples.py` (`0fff9ecc...`) and reproduces exact `plan.pin` `f27d7bf05c3c7c153e10c85eb5067331fb5ae07e62e7e3e0b03446025bf6632c`.
- Isolated Docker (`python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`) oracle checks: baseline `0/5` passed (`visible_examples_ok: false`), reference `5/5` passed.
- Deterministic extraction check (`_adjust_score` in `extract-fixture/pipeline.py`): `compile_ok: true`, isolated `container_effects.compare` `4/4` `match` (`source_changed: true`).
- Installed `refactor-kernels 0.1.0` (`sorust_artifacts_sha256: 5e6250f1...`): `parity_match: true` across 12 synthetic commits (`7` hotspots, `3` coupling edges, `3` candidates).
- Live local Ollama `qwen3.5:4b` (`d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df574bf2d6e92e38c04`): `5/5` written in `50092 ms` (`1063` input tokens, `285` output tokens), `ticket_id` normalized via `local-import-relocated`, isolated container evaluation `5/5` passed (`visible_examples_ok: true`), and `reference_vs_candidate` `observed_match: true` across all 5 functions.
- Sanitized evidence recorded in `semcod/gitev/docs/slm-model-matrix-qwen35-4b.report.json` (`publication_authorized: false`).
- Full test suites via `wellman run`: `semcod/gitev` 629 passed (2 skipped, 10 subtests), `semcod/uriops` 31 passed (1 skipped), `scripts` 40 passed.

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
