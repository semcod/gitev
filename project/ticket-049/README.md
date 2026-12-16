# Ticket 049: Derive bounded SLM hints from reference code and expose verified slice inputs

- **ID**: ticket-049
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the continuation request for small-model refactoring with GitEv and Koru. Deliver only the declared paths, verify and request independent review.

## Acceptance criteria

- [x] AC-01: Add optional bounded cues from declared Python examples with verifiable source locations.
- [x] AC-02: Bind one selected slice to a verified job request without executing project input.
- [x] AC-03: Compare baseline, examples, automatically derived hints and manual guidance on local synthetic tasks.

## Results

The package, URIOps and script checks passed 504 cases with three skips. Replayed all 40 synthetic replies with the isolated Willbench runner. [Read the evidence and Koru usage guide](../../semcod/gitev/docs/slm-slices.md).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 53 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
