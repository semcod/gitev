# Mesh analysis preview

`gitev-mesh plan --root ~/github --org semcod > jobs.json`

Split the array into individual job JSON files, transfer them to trusted workers with matching local clones, and run `gitev-mesh worker --root ~/github --job job.json > receipt.json`. Collect receipts into a JSON array and run `gitev-mesh collect --jobs jobs.json --receipts receipts.json`.

Transport is external; no native URIBus dispatch, authentication, retries, or remote execution is implemented. Receipts contain history metadata and symbol names; treat as sensitive. SHA-256 checks consistency, not authenticity. Use stable trusted clones without replace refs or concurrent changes. HEAD is checked before and after scanning, not locked. The collector returns raw receipts, not an organization benchmark. No mutation authority is granted.
