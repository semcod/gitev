# Ticket 084: Compare GitEv SLM refactoring behavior in isolated containers

- **ID**: ticket-084
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-17

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION covers the requested implementation, tests and
protected publication. Codex implements the feature. GitEv runs the behavioral
probes and Cotutorial qualifies a synthetic before/after pair. OneDev and the
independent Validator own publication.

Add the G6 comparison step described in the
[GitEv refactoring programme](../../docs/refactoring/gitev-refactoring-programme.md).
Compare specified Python cases from separate source trees using the existing
container verifier. Report source, result and side-effect digests. The caller
supplies the cases and a pinned local image.

Tracking issue [semcod/gitev#86](https://github.com/semcod/gitev/issues/86).

## Acceptance criteria

- [x] AC-01. Run the same function and cases in two separate read-only source
  mounts with networking disabled. Report changed behavior or an unavailable
  observation as a nonzero result.
- [x] AC-02. Qualify an unchanged extraction and reject a synthetic behavioral
  regression in the real isolated runtime.

`make check` passed 658 tests and skipped three. Cotutorial run
`run_gitev-slm-compare-qualification_79454185` reproduced matches, a behavior
change and an unavailable observation with a digest-pinned Docker image.
