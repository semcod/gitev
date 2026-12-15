# RC4 — deployment candidate

Regression: 393 passed, 3 skipped, 8 subtests passed (separate suites). 87 CLI entry points imported and callable. Installer shell syntax checked; clean installation not tested. No native Podman/Ollama/URTLog/Lockerless qualification. Production and publication remain blocked. No runtime source changes from RC3.6.

## Deployment
Run scripts/install.sh, activate .venv, then make qualify-podman and make qualify-ollama with the approved local image and endpoint. Run make demo-autonomous after successful preflight. See RC3.6.md. Never distribute private trust files or secure state.

## Remaining P0
- Clean installation and dependency audit
- Native rootless Podman and rollback
- Native D1/Qwen3 repair E2E
- Lockerless and URTLog integration
- Authenticated evidence and production policy review
- Full CLI functional checks
