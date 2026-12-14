# Distributed AST cache exchange

Export on host A: `gitev-cache-exchange --db history.sqlite export > ast.json`.
Transfer ast.json through an approved transport. Import on host B: `gitev-cache-exchange --db history.sqlite import --bundle ast.json --trust-producer`.
Only import from trusted producers within the same confidentiality boundary. SHA-256 checks integrity, not authenticity or correctness of AST results. Entries may contain sensitive literals. Exact parser version required. Existing conflicting entries cause transactional rollback. No remote transport, signing, size limits or retention are implemented. The existing benchmark reads imported entries automatically on commit-cache misses. No execution authority is granted.
