# RC1.2 — Local executor policy preview
Optional --local-policy JSON with plan_sha256 (digest_json_strict of parsed plan), projects (exact project IDs), operations (allowed DSL operation names). Preflight before copying and check each step. Implicit model and deterministic repairs denied in this mode. Existing legacy mode remains unchanged. This is not authenticated Policy DSL enforcement; no production authorization. Trusted operator must supply policy independently. No durable nonce or artifact verification yet.
Tests: rc12-tests.txt. Native execution not qualified.
