# Ticket 076: Route strategy benchmark model calls through api.oqllm.com

- **ID**: ticket-076
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

Complete the GitEv model route switch for the strategy benchmark after ticket-075 introduced the shared OQLLM client. Use cloud /v1/decide and OpenAI-compatible chat by default while retaining explicit loopback origins.

## Acceptance criteria

- [x] AC-01: strategy_benchmark routes d1 decisions and code model chat through api.oqllm.com by default.
- [x] AC-02: strategy benchmark and full gitev test suites pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
