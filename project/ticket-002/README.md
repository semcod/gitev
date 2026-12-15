# Ticket 002: Map workspace workstreams and error catalog

- **ID**: ticket-002
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-14

## Goal and scope

Extend `.governance/manifest.json` (`coordination.workstreams.application.ownedPaths`) additively to cover all existing `semcod/gitev` workspace paths (`semcod/**`, `wellmanifest/**`, `demo/**`, `RC*.md`, `PREVIEW*.md`, `scripts/install.sh`, `scripts/qualify.py`, root build/self-audit manifests), ignore `.hypothesis/` in `.gitignore`, and add the `wellmanifest/logs` consumer error catalog `errors/README.md`.

## Acceptance criteria

- [x] AC-01: `./project/governance-check.sh --base main` passes (`GOV-PASS`, 0 errors, 0 warnings).
- [x] AC-02: `wellman check --json` resolves `GOV-LOGS-MISSING`.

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
| Estimated effort | 54 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
