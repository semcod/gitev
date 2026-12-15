# Ticket 025: Add SPDX license and RECORD SHA-256 verification to python_supply

- **ID**: ticket-025
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-15

## Goal and scope

Implement RC5.7 `SUPPLY-505` (SPDX license extraction and validation into CycloneDX
components + `license_findings`) and `SUPPLY-506` (PEP 376 `.dist-info/RECORD`
SHA-256 + byte-size + non-symlink regular-file integrity verification into
`artifact_findings` and `verified_file_count`) in `scripts/python_supply.py`,
with deterministic unit and CLI tests in `scripts/test_python_supply.py`.

## Acceptance criteria

- [x] AC-01: `inventory()` extracts SPDX license expressions (`License-Expression`, unambiguous `Classifier` entries, canonical single-line `License` aliases), emits `licenses` on CycloneDX components, and records unrecognized/missing packages in `license_findings`.
- [x] AC-02: `inventory()` verifies `RECORD` SHA-256 digests (`hmac.compare_digest`), byte sizes, and non-symlink regular files (`O_NOFOLLOW`), failing closed on tampering/unsupported algorithms/missing records and preserving `vulnerability_verified: False` and `production_ready: False`.
- [x] AC-03: `scripts/test_python_supply.py`, `make check` under `.venv` and `/usr/bin/python3`, `./project/governance-check.sh --base main`, and `wellman check --json` pass.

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
