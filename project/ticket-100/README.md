# Ticket 100: Declare .cache ownership in governance workstream for v0.20.181 adoption

- **ID**: ticket-100
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-22

## Goal and scope

Declare `.cache` under `coordination.workstreams.governance.ownedPaths` in `.governance/manifest.json` so `semcod/gitev` can adopt published `wellmanifest/new-project` `v0.20.181` (which ships the empty `.cache` seed introduced in `v0.20.178`, `ticket-547`). Config-only prerequisite; no code or foreign worktree changes.

## Acceptance criteria

- [x] AC-01: Add `.cache` to `coordination.workstreams.governance.ownedPaths` in `.governance/manifest.json`.
- [x] AC-02: Pass `./project/governance-check.sh --base main` and `wellman check` cleanly.

## Tracking boundary

This directory stores only the bounded intent and validation criteria for `ticket-100`.
