# RC3.5 — durable URTLog delivery intent

`gitev start` accepts `--urt-state PATH --urt-principal NAME` together. The recipe executor records delivery intent in `learning-delivery.sqlite` before calling the existing URTLog SDK adapter. An uncertain delivery is not automatically retried. The terminal execution report remains available for manual reconciliation. This is per-session deduplication, not exactly-once delivery across hosts. Keep the session directory private.

Lockerless is not included in this workspace; its API has not been verified. Private trust files remain required. Native URTLog and Podman/Ollama are not qualified. Production remains blocked.

Tests: see rc35-tests.txt. No full regression performed.
