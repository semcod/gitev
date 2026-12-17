# Ticket 075: Route GitEv model calls through api.oqllm.com

- **ID**: ticket-075
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to use api.oqllm.com for models in GitEv and Diagit. Route decisions, SLM generation, streaming patches and qualification through https://api.oqllm.com with credentials from OQLLM_API_KEY or ~/.config/oqllm/credentials.json; keep explicit loopback origins available for local testing.

## Acceptance criteria

- [x] AC-01: GitEv defaults to https://api.oqllm.com for decision and chat calls, sends the OQLLM bearer key, and keeps explicit local origins working.
- [x] AC-02: Decision requests use the cloud /v1/decide shape while local /v1/systemone remains supported; SLM run and stream use cloud OpenAI-compatible chat.
- [x] AC-03: Tests and the live smoke against api.oqllm.com pass (gitev 568 passed, 2 skipped; uriops 31 passed, 1 skipped; scripts 40 passed).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
