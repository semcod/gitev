# Ticket 029: Support Ollama System One d1:3b decision endpoint and structured patch schema

- **ID**: ticket-029
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Add compatibility with Ollama `0.40.12` native decision (`d1:3b` on `/v1/systemone`) and grammar-constrained structured patch generation (`qwen3:4b`/`qwen3:8b`):
- Update `semcod/gitev/gitev/ollama_runtime.py` (`select`) to fall back cleanly to `POST /v1/systemone` when `/api/chat` returns HTTP 400/502 with `"does not support chat"`.
- Define `PATCH_SCHEMA` and optional `response_format` forwarding in `semcod/gitev/gitev/stream.py`, wired in `semcod/gitev/gitev/model_repair.py` and `scripts/ollama_qualify.py` when invoking `stream.generate`.
- Cover both additions with unit tests in `semcod/gitev/tests/test_ollama_runtime.py` and `semcod/gitev/tests/test_stream.py`.

## Acceptance criteria

- [x] AC-01: Existing `/api/chat` callers and tests remain unchanged and passing; `/v1/systemone` fallback handles choice selection, `STOP`, and invalid responses fail-closed.
- [x] AC-02: `PATCH_SCHEMA` constrains `qwen3` outputs without altering default `stream.generate` callers.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 68/100 |
| Complexity | L |
| Estimated effort | 71 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
