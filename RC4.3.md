# RC4.3 — Final Security Review (partial)

13 targeted tests passed. Hardened lock ownership, permissions and hardlinks; trust-file hardlinks; secure-state overlap with suite/output; reject symlink or nonregular grant ledger. No production authorization.

## Remaining P0
- Separate executor and signer OS identities; Python callback is not a security boundary.
- Canonical secure-state per host; alternate ledgers permit replay; protect against database deletion and rollback.
- Atomic snapshots and exclusive OS-level sandbox access; flock is cooperative; checks have TOCTOU windows.
- Bind model identity, endpoint and inference limits to grants; qualify native Podman, Ollama, URTLog and Lockerless.
- Authenticate release evidence; release_gate currently always blocks.
- Clean install, dependency lock and vulnerability audit; full regression after changes.
- Review logs for secrets and process cleanup; no native tests performed.

Operator: install in clean venv, run make qualify-native with approved local image, then native_qualify.py --demo with approved image and new output directory. Review reports; do not publish secrets or secure state. No GitHub changes.
