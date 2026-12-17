# Ticket 083: gitev: extract blocks nested inside With statements

- **ID**: ticket-083
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the GitEv refactoring program (PLF-26080).
Allow `gitev.slm extract` to lift complete statement blocks nested directly in a
`With` body while leaving the `With` header and context lifetime in the enclosing
function. Names bound by `With ... as` are inputs, outputs consumed after the
`With` are returned, returns inside the block still exit the context, and augmented
assignment targets count as reads of earlier bindings.

## Acceptance criteria

- [x] AC-01: Blocks directly inside a `With` body extract to a module helper with the `With` header preserved and optional context variables passed as inputs.
- [x] AC-02: Outputs used after the `With`, and returns inside the block, preserve context-manager exit behavior in regression tests.
- [x] AC-03: Unit tests, the full gitev suite, and `project/governance-check.sh` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
