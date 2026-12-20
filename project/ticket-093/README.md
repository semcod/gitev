# Ticket 093: Extract Sorust co-change refactoring kernels distribution

- **ID**: ticket-093
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION: continuation of programme PLF-012, package slice PLF-025. Deliver a separate installable semcod/refactor-kernels distribution inside the GitEv source-owner repository, using the Sorust dual artifact backend. Extract the deterministic co-change support aggregation from gitev.analyze; preserve pair order, duplicate counts, the per-event 100-entity bound and file/function separation. No new repository, model or write-execution authority. Wire consumers in a later admitted ticket.

## Acceptance criteria

- [x] AC-01: Native pair aggregation matches the existing Python semantics, including ordered results and boundary inputs.
- [x] AC-02: Produce a Sorust-built installable wheel with verified native artifact and C ABI, plus reference backend.
- [x] AC-03: Benchmark real GitEv history and report exact equivalence and measured runtime before consumer adoption.

## Verification

- Sorust-built Linux x86_64 wheels for CPython 3.12 and 3.13: 17 package tests passed on each interpreter. Rust unit tests: 2 passed.
- 305 real historical commits from GitEv, reDUP and AlgItEx yielded 66,779 distinct pairs with identical ordered counts. The median paired speedup was 1.65× on CPython 3.13 and 1.54× on CPython 3.12.
- Final CPython 3.13 wheel and source distribution built from the same package source and the wheel passed installation and tests. The standard governance check passed.
- The package is independently installable. GitEv consumer adoption requires its own admitted slice.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 44 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
