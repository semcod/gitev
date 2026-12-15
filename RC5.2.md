# RC5.2 Authorization Broker (preview)
Linux Unix socket verifier, reusing execution_authorization.authorize. SO_PEERCRED checks both peers; a fixed broker database consumes nonce. No signing endpoint. Run as operator with private state and trust file, socket in an administrator-provisioned directory accessible only to operator and executor. Example:

```
python -m gitev.authorization_broker --socket /run/gitev-auth/broker.sock --trust-file /var/lib/gitev/operator/trust.json --state /var/lib/gitev/operator --allowed-uid $(id -u gitev-executor)
```

Client API: request_grant(path, envelope, binding, broker_uid). Binding must be independently computed by trusted executor. Existing launcher is unchanged; do not treat this preview as a mandatory authorization boundary. Separate ledger does not prevent replay across legacy and broker paths. No systemd service or cross-UID deployment tested. Socket directory must be protected; socket itself is mode 0666 with peer checks. Sequential server can be subject to denial of service. No production authorization.
