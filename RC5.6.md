# RC5.6 — Authenticated release evidence

API `gitev.release_evidence.review_authenticated` binds signed evidence and report bytes to an independently trusted release manifest digest and registry epoch. It requires every existing release gate check, validates report status, and consumes the challenge nonce through the existing SQLite ledger. Successful review remains review_only; publication and production readiness remain false.

The report format requires check, status, manifest_sha256, registry_epoch. Existing native reports need a trusted sensor adapter; do not convert unverified reports to PASS. The caller must independently verify the manifest against actual distribution files and protect the trust keys and ledger. No broker or CLI integration yet. Synthetic tests only; no native qualification.
