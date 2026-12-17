# Ticket 072: Return only helper outputs read after extraction

- **ID**: ticket-072
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to pilot GitEv refactoring on semcod projects. The deterministic extractor treated any earlier or later mention of a name as a use, so a block that bound a name also reassigned later returned it as an output.

## Acceptance criteria

- [x] AC-01: Extracted outputs include only names bound in the block that are read after it before an unconditional rebind, and a shadowed local is not returned.
- [x] AC-02: Existing extraction tests pass and the new regression test proves the receipt and generated call site omit the shadowed name.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
