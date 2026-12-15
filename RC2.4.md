# RC2.4 — explicit model repair (preview)

The executor accepts a single explicit `refactor.model_repair` step with arguments `project` and `source`. It must be included in the plan-bound local policy and invoked through the trusted Python `sandbox_transaction.execute_granted` API. The existing authorization callback is a trusted internal interface, not a security boundary against arbitrary Python callers. Use the default local Ollama port 11434. The existing D1 selector and Qwen3 generator are reused, with one attempt, typed patch validation and final independent tests. Refresh the registry before the repair step. Failed repair rolls back the session. Implicit fallback remains denied.

This is an executor-level extension, not yet a registered Wellmanifest compiler operation. CLI integration, native inference, strict total inference deadline and production qualification remain pending. Cooperative locks do not prevent external writers. Tests use injected model/sensor responses.
