# Ticket 023: Fix runtime_launcher module entrypoint

- **ID**: ticket-023
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Add the missing `if __name__ == '__main__': raise SystemExit(main())` guard to
`semcod/gitev/gitev/runtime_launcher.py` so `python -m gitev.runtime_launcher`
executes `main()` rather than exiting silently with status `0`, and add
subprocess regression coverage in `semcod/gitev/tests/test_runtime_launcher.py`.

## Acceptance criteria

- [x] AC-01: `semcod/gitev/gitev/runtime_launcher.py` includes `if __name__ == '__main__': raise SystemExit(main())`.
- [x] AC-02: `semcod/gitev/tests/test_runtime_launcher.py` covers `python -m gitev.runtime_launcher` (`init`, `status`, and missing-subcommand exit code) and passes under both `.venv` and `/usr/bin/python3`.
- [x] AC-03: `./project/governance-check.sh --base main` and `wellman check --json` pass after commit.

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
