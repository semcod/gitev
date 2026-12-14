# Local automatic mesh dispatch (v0.70)

`gitev.mesh_dispatch.dispatch` connects the existing CPU scheduler, HMAC envelopes,
transaction ledger and receipt collector. Supply jobs, worker snapshots, registry
epoch, endpoints (worker ID to repository root and SQLite ledger), coordinator ID,
per-worker request/response keys and explicit project allowlists. Keys must come
from a trusted secret store. The default clock is wall time; the local worker
also uses wall time. No network transport, GPU execution, native Policy DSL or
URIBus dispatch is enabled. No automatic retries or failover. Ledger deduplication
is local to each database; changing worker can repeat read-only analysis.
The report contains placement, events and verified receipts; incomplete batches
remain incomplete. Authentication refers to local HMAC checks, not remote identity.
Run `PYTHONPATH=.:../uriops pytest -q tests/test_mesh_dispatch.py`.
