# Preview 6 — qualification runner

Run `python scripts/qualify.py --out /tmp/gitev-qualification --timeout 180` from the installed environment. Each suite has a separate log and timeout. The recipe E2E suite uses a trusted local fixture runner, not native containers. The report never grants production or publication authorization.

Current environment: Docker, Podman, Ollama and nvidia-smi absent. Native qualification remains blocked. The initial qualification invocation was interrupted by the execution environment during recipe E2E; remaining suites were run separately. No production readiness claim is made.
