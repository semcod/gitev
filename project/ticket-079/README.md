# Ticket 079: Support nested nonlocal in extracted blocks

- **ID**: ticket-079
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the program wave C pilot on diagit _dispatch. Deterministic extraction refused any function containing nested nonlocal and misread a sibling branch's local rebinding as a needed output.

## Acceptance criteria

- [x] AC-01: Nested nonlocal is accepted when its target is bound in the extracted block and rejected when the target lives outside the block.
- [x] AC-02: Output analysis tracks reads and definite bindings through If and Try branches; sibling local reuse is not returned.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
