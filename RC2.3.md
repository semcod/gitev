# RC2.3 — Exclusive sandbox transactions (API preview)

Use `gitev.sandbox_transaction.execute_granted` with the existing execution grant, trusted keys and a private persistent state directory. All cooperating callers must share the same state directory. Locks are held for the complete execution; the grant is consumed before copying. The existing executor rechecks the authorized inputs before copying and at integrity checkpoints. A failed attempt consumes its grant. No automatic retry.

This is an opt-in API, not mandatory CLI authorization. Existing direct executor calls remain possible. Locks are advisory, local, and cover exact canonical project roots, not arbitrary overlapping roots or external writers. No atomic filesystem snapshot or native container test. Trust keys and ledger must be protected independently. The tests use a mocked executor for the new integration. Production remains blocked.
