# RC6 — production qualification collector

Run in a dedicated installed venv, with a locally approved image digest:

    make qualify-production IMAGE="$APPROVED_IMAGE_DIGEST" PRODUCTION_OUT="$HOME/gitev-production-001"

For an optional interactive demo, invoke scripts/production_qualify.py with --demo. Output must be outside the workspace and must not exist. Timeout applies to each outer stage, including nested runners. Increase it for regression. The collector always exits 1 because production gates remain unresolved. Reports are local and unsigned; review for secrets before sharing. Process group termination does not guarantee cleanup of detached processes or containers.

Actual local run: isolation, supply and native stages blocked; regression not run. Two input validation tests passed. Placeholder image digest used only for diagnostics. Historical RC4 regression is not current evidence.

## Remaining operator tasks

- Clean installation and pip check in dedicated venv.
- Rootless Podman and actual approved image; native isolation and rollback tests.
- Ollama D1/Qwen3 inference and authorized model repair E2E.
- Broker under separate UIDs, central-only authorization, immutable baseline.
- Lockerless, URTLog and URIBus native integration.
- CVE, licenses, artifact integrity and authenticated release evidence.
- Full regression and independent security review.
