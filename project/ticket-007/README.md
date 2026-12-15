# Ticket 007: Add audited RC3.2 demo and RC3.3 podman qualification scripts

- **ID**: ticket-007
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Deliver the audited RC3.2 demo harness (`scripts/demo.py`, `scripts/test_demo.py`, `RC3.2.md`), RC3.3 Podman qualification harness (`scripts/podman_qualify.py`, `scripts/test_podman_qualify.py`, `RC3.3.md`), and `Makefile` targets (`PYTHON ?= python3`, `test-scripts`, `demo`, `demo-prepare`, `qualify-podman`) in the `application` workstream.

Audit hardening included:
- Reject leading `-` argument injection in container image references (`podman_qualify.py`, `demo.py`).
- Pass `--` before the image argument in `podman image inspect`.
- Initialize `checks["local_image"] = False` and create `args.out.parent` before writing JSON reports in `podman_qualify.py`.
- Validate digest-pinned `--image` before creating `--out` / `secure` directories in `demo.py`, and set explicit `0o755`/`0o644` permissions on the mounted `suite/` directory for container UID `65534:65534` compatibility while keeping `out/` and `secure/` at `0o700`.
- Expand unit tests (`test_demo.py`, `test_podman_qualify.py`) covering argument-injection rejection, missing local image, upfront validation, and mocked `APPROVE -> execute_granted -> export` E2E flow.
- Add `check` target (`check: test test-scripts`) and disable pytest cache/plugin autoload in `test-scripts` so dynamic `semcod` OneDev verification (`make check`) executes cleanly.

## Acceptance criteria

- [x] AC-01: `make PYTHON=.venv/bin/python check` passes (`gitev` + `uriops` OK and `test-scripts` `9 passed`).
- [x] AC-02: `make PYTHON=.venv/bin/python test-scripts` passes (`9 passed`).
- [x] AC-03: `make PYTHON=.venv/bin/python test` passes (`gitev` and `uriops` suites exit 0).
- [x] AC-04: `scripts/qualify.py` passes all 4 checks (`gitev`, `recipe_e2e_fixture`, `uriops`, `refactoring`).
- [x] AC-05: `./project/governance-check.sh --base main` passes with `0 errors, 0 warnings`.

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
| Estimated effort | 50 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
