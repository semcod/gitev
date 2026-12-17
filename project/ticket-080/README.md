# Ticket 080: Track definite bindings through Try and compound branches in extraction

- **ID**: ticket-080
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the GitEv refactoring program wave C pilot on planfile _process_external_ticket. Extraction lost definite bindings after Try statements and treated exception handler variables reused in sibling branches as unbound inputs.

## Acceptance criteria

- [x] AC-01: Definite binding analysis tracks Try bodies, terminating handlers, else/finalbody and compound branch effects.
- [x] AC-02: Extracted block reads use statement effects and exception-handler variables; full gitev suite passes (578 passed, 2 skipped).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
