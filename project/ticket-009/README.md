# Ticket 009: Add Makefile check target for dynamic OneDev verification

- **ID**: ticket-009
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Update `Makefile` `test:` to run `semcod/gitev/tests` and `semcod/uriops/tests` via `pytest -q -p no:cacheprovider -p no:wellmanifest_governance` (so optional-dependency `pytest.importorskip('networkx')` / `hypothesis` and parametrized tests execute cleanly without crashing `unittest` discovery in offline OneDev executors) and add `check: test test-scripts` so the dynamic `semcod` account profile in `onedev-agent` runs cleanly.

## Acceptance criteria

- [x] AC-01: `grep -q "^check:" Makefile` matches `check: test test-scripts`.
- [x] AC-02: `make PYTHON=.venv/bin/python check` passes (`306` gitev pytest + `32` uriops pytest + `9` script pytest).
- [x] AC-03: `./project/governance-check.sh --base main` passes with `0 errors, 0 warnings`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 40/100 |
| Complexity | M |
| Estimated effort | 40 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
