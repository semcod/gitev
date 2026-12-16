# Ticket 041: Verify GitEv with d1:2b and qwen3.5:4b and record local runtime results

- **ID**: ticket-041
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION covers the requested local run of GitEv with
`d1:2b` and `qwen3.5:4b`. Compare the built-in paths with direct model probes.
Record evidence in the [native runtime report](../../docs/analysis/native-runtime-qualification.md)
and update the documentation index. Application changes and publication are outside this run.

The user approved a local report update covering the repair in ticket 043.
PLF-001 extends this report to Docker regression tests, local model digests,
optional integrations and resource measurements. The user authorized local
commits, push, a pull request and independent validation for merge.

## Acceptance criteria

- [x] AC-01 Run the preview and both models on identical Git history and check the recorded decisions.
- [x] AC-02 Compare the stock repair path with direct model calls and verify synthetic patches without executing them.
- [x] AC-03 Record the test counts, model results, integration gaps and limits in the indexed report.
- [x] AC-04 Record the live results and limits for the native selector in ticket 043.
- [x] AC-05 Verify the Docker results, test dependencies and model evidence before publication.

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
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
