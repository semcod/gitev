# RC5 — Integration closure (partial)

Production remains blocked. Hardened the local grant ledger: private mode required for existing database and SQLite sidecars; new database precreated with mode 0600. Eight new negative test cases cover public files and symlinks. This is not OS-level isolation and does not eliminate TOCTOU or alternate state directories.

## Remaining P0
- Separate operator, executor, model and sensor identities at OS level; keep signing keys outside candidate mounts.
- Configure a single administrator-controlled ledger and lock namespace.
- Bind model identity and limits to grants; verify immutable snapshots.
- Run clean installation and native Podman/Ollama qualification; obtain Lockerless and URTLog contracts.
- Authenticate release evidence and audit dependency vulnerabilities.

Run `make qualify-native IMAGE="$APPROVED_IMAGE_DIGEST" NATIVE_OUT="$HOME/gitev-native-rc5"` on the target host. Do not publish production artifacts based on this report alone.
