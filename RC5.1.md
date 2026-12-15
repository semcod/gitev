# RC5.1 — OS identity provisioning preview

Adds systemd-sysusers and tmpfiles templates and read-only identity preflight. No accounts or services are created automatically. Review the templates before using administrator privileges on a dedicated host.

    sudo systemd-sysusers deploy/systemd/gitev.conf.sysusers
    sudo systemd-tmpfiles --create deploy/systemd/gitev.conf.tmpfiles
    make qualify-isolation

The preflight checks distinct non-root UIDs, private role directories and root-owned parent. It does not prove cross-user access denial, service isolation, group/ACL isolation or secure IPC. Existing HMAC verification requires shared secret material in the executor; do not copy operator keys into model or sensor directories. A separate authorization broker and fixed ledger namespace are still required. No runtime service units are enabled or supplied because the broker contract is not yet implemented. Existing runtime remains unchanged and is not production-ready.

Four tests passed; actual preflight blocked because identities are absent. Next: administrator-owned authorization broker, peer credential verification, fixed ledger, service units and native negative access tests.
