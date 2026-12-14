# RC2.2 — execution grant API preview

Adds a separate HMAC execution-grant domain, binding the plan (including registry revision), local policy, project paths and inventories, test suite inventory, image, roots and engine. SQLite consumes a nonce once. The API is not yet wired into the executor or CLI; release evidence remains separate. Trust keys and database must be independently controlled. Inventory exclusions and non-atomic snapshots remain limitations. No production authorization is granted.

Tests: see rc22-tests.txt. Next: integrate grant verification before sandbox preparation and recheck copied inventory; require independently configured trust and ledger; qualify end-to-end.
