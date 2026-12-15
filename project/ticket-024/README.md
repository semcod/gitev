# Ticket 024: Integrate authenticated release evidence into release_gate CLI

- **ID**: ticket-024
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Complete RC5.6 `EVID-509` by integrating `gitev.release_evidence.review_authenticated`
into `semcod/gitev/gitev/release_gate.py` CLI while preserving legacy `--report`
fail-closed behavior and `grant_files.py`-equivalent private trust/file/symlink guards.

## Acceptance criteria

- [x] AC-01: `gitev.release_gate.review_authenticated_files` loads bounded non-symlink manifest, envelopes, scopes, challenge, artifacts, and `0o600` owner-only trust keys without circular imports.
- [x] AC-02: `gitev.release_gate.main` supports authenticated mode (`--manifest`, `--expected-digest`, `--envelopes`, `--trust-file`, `--scopes`, `--challenge`, `--artifacts-dir`, `--db`, `--now`, `--max-age`) returning `0` only on `review_only`, never `production_ready=True` or `publication_authorized=True`, and rejects mixed/incomplete CLI flags.
- [x] AC-03: `tests/test_release_gate.py`, `make check` under `.venv` and `/usr/bin/python3`, `./project/governance-check.sh --base main`, and `wellman check --json` pass.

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
| Estimated effort | 55 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
