# Ticket 107: Run PLF-049 three-variant context ablation via OQLLM qwen2.5-coder:14b (GV-03)

- **ID**: ticket-107
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-24

## Goal and scope

Execute the existing PLF-049 context-ablation comparison (`none`, `apifit_minimal`, `evidence_bundle`) with identical model (`qwen2.5-coder:14b` via `https://api.oqllm.com`), matrix, seed, temperature, token/time limits, and frozen holdout digests, documenting `qwen3.5:4b` / `qwen3:4b` (`502 / tellmesh_grant_request_failed 401`) and `deepseek-v4.1-flash-*` (`502 / upstream_error`) probes honestly.

## Acceptance criteria

- [x] AC-01: `semcod/gitev/docs/slm-context-ablation-qwen25-coder-14b.report.json` records separated `first_attempt`, `retry`, `abstention`, and `cost` metrics with verified frozen holdout digests, and `pytest -q semcod/gitev/tests/test_slm_benchmark.py` passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
