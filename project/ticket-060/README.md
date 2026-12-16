# Ticket 060: Add gitev.slm run: a verified local Ollama runner with replayable receipts

- **ID**: ticket-060
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-16

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION under the user request to plan and improve GitEv (programme item G1, docs/refactoring/gitev-refactoring-programme.md). Replace ad-hoc pilot scripts with a verified, replayable local Ollama runner.

## Acceptance criteria

- [x] AC-01: `python -m gitev.slm run` rechecks the pin and each prompt before dispatch and writes only complete replies, exclusively.
- [x] AC-02: Existing replies are kept, so a second run with a stronger model fills only missing jobs.
- [x] AC-03: The receipt records model digest, options and answer SHA-256, never prompt or answer text; live replay on the swop pilot reproduced all three answer hashes.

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
