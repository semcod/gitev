# Ticket 081: Ignore lambda and comprehension locals in extraction reads

- **ID**: ticket-081
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the GitEv refactoring program wave C. Extraction counted lambda parameters and comprehension targets reused after a block as reads, producing false outputs. Make _loads scope-aware for lambda, comprehension, function and class locals.

## Acceptance criteria

- [x] AC-01: Lambda parameters and comprehension targets are excluded from enclosing-scope reads while closure reads remain.
- [x] AC-02: Regression tests pass and the full gitev suite passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
