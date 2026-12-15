# Ticket 030: Recognize cross-repository integration sensor in sensor_policy facts

- **ID**: ticket-030
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Recognize the cross-repository `integration` sensor emitted by `gitev.integration.run` inside `gitev.sensor_policy.facts` so `refactor.model_repair` and `ollama_runtime.select` treat `{'integration'}` as complete regression evidence without weakening incomplete single-sensor rejections (e.g. `{'syntax'}`).

## Acceptance criteria

- [x] AC-01: `sensor_policy.facts` accepts `{'syntax', 'unit'} <= sensor_set or sensor_set == {'integration'}` and preserves `unknown` / partial-sensor rejection.
- [x] AC-02: `tests/test_sensor_policy.py` verifies `integration` regression acceptance and rejection cases.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
