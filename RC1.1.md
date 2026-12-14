# RC1.1 Authenticated Evidence

Python API: gitev.evidence_auth.assess(envelopes, trust, scopes, challenge, now=...). Reuses mesh_auth HMAC-SHA256. Trust maps sensor names to secret bytes (minimum 32 bytes); scopes maps sensors to allowed check names. Challenge must be independently generated and contain transaction, source_sha256, registry_epoch and a fresh 64-hex nonce. Each signed payload includes those fields plus check, status and artifact_sha256. Audience release-review, kind qualification. Default freshness 300 seconds. Use independent trusted sensor processes; never expose keys to candidate code or LLMs.

Complete evidence is review_only, never production authorization. No persistent nonce consumption, artifact byte verification, sensor attestation or CLI integration yet. Existing release gate remains blocked. Tests use synthetic signed evidence, not native infrastructure. See rc11-tests.txt.
