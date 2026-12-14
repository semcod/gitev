# RC2.1 — Mandatory local policy

Recipe execution now requires an explicit local policy in the Python API and recipe CLI. Session orchestration validates the policy before probing the engine or creating session state. Read-only diagnostics remain available. Implicit model and deterministic repairs are denied. Existing callers must supply a policy; legacy repair tests need migration to explicit authorized DSL operations. This is not a production authorization boundary: authenticated evidence and exclusive sandbox access are not integrated. No native runtime tests or full regression were run.

Targeted regression: see rc21-tests.txt.
