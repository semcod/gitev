# Ticket 050: Bound small model repairs and reject incomplete proposals

- **ID**: ticket-050
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the request to continue the GitEv pilot and resolve outstanding failures. Reproduce the local sandbox run through the supported CLI, retain explicit opt-in and submit for independent review.

## Acceptance criteria

- [x] AC-01: Constrain the generator response, reject incomplete output without writing and support an opt-in single-word edit.
- [x] AC-02: Keep candidate and control probe coverage through rollback and test the CLI on the earlier pilot input.
- [x] AC-03: Review failed small-model prompts and document measured results and limits.

## Results

The GitEv package, URIOps and script checks passed 528 tests with three skips. Two local CLI repairs restored the source byte for byte. A timeout on another attempt prompted an interrupted-stream regression test. The first ten-task comparison improved from seven to nine successful repairs. These are tuning examples. See [the operating guide](../../semcod/gitev/docs/slm-slices.md). Follow up with the independent pilot report.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | L |
| Estimated effort | 80 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
