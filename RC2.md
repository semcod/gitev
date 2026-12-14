# RC2 — evidence ledger preview

`gitev.evidence_ledger.assess_once` wraps the existing evidence verifier. Supply a trusted mapping of check names to artifact bytes and a persistent SQLite path. A complete authenticated batch with matching artifact hashes consumes its nonce atomically. Duplicate nonce or database error blocks review. Invalid evidence does not consume the nonce. Keep the database and keys outside candidate access. This API is not wired into the executor or release CLI; production remains blocked. No native integration tests were run.
