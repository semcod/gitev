# Ticket 031: Pass bounded integration diagnostics and registry symbols to model_repair

- **ID**: ticket-031
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Pass bounded cross-repository integration test diagnostics and discovered registry symbols to `gitev.model_repair.repair`:
- Include bounded `log[-4000:]` on `probes['integration']` in `semcod/gitev/gitev/integration.py` so `sensors.compare` retains failure tracebacks on regressions while leaving passing diagnostics empty.
- Include bounded `available_symbols` (`module`, `symbol`, up to 64 entries) from `registry/current.json` in `semcod/gitev/gitev/model_repair.py` so `qwen3` can repair moved cross-repository imports accurately.
- Verify both behaviors in `tests/test_integration.py` and `tests/test_model_repair.py`.

## Acceptance criteria

- [x] AC-01: Integration regressions include bounded `'diagnostic'` output while passing runs keep `'diagnostic' == ''`.
- [x] AC-02: `model_repair.repair` includes `'available_symbols'` from `registry/current.json` in its generation payload.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 60/100 |
| Complexity | M |
| Estimated effort | 53 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
