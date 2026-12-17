# Ticket 077: Route GitEv native advisor decisions through api.oqllm.com

- **ID**: ticket-077
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

Complete the api.oqllm.com routing for all GitEv model paths. native_advisor keeps the URTLog decision adapter but supplies a cloud post_json transport to https://api.oqllm.com/v1/decide using OQLLM_API_KEY or the oqllm credentials file.

## Acceptance criteria

- [x] AC-01: native_advisor dispatches /v1/decide HTTP through api.oqllm.com with bearer authentication.
- [x] AC-02: Advisor tests and governance-check pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
