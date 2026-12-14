# Mesh authentication preview

`gitev.mesh_auth` provides HMAC-SHA256 envelopes for read-only mesh jobs and receipts. Provision separate random keys (at least 32 bytes) out of band. Trust maps must be restricted to the expected peers and direction. `sign`, `verify`, `worker`, and `collect` are Python APIs, not a network service. The worker verifies sender, audience, kind and freshness before calling the existing mesh analyzer. The collector checks the expected worker and existing receipt contract.

This does not encrypt data, prevent replay inside the freshness window, or prove correctness of analysis. Use TLS and persistent transaction deduplication before network deployment. Shared keys do not provide non-repudiation. No native URIBus integration is claimed. Only envelope unit tests were run in this iteration.
