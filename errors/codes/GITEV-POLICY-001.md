# GITEV-POLICY-001: Execution policy, model_profile, or cryptographic grant ledger rejected

## Error DSL

```log-error-dsl
{"category":"AUTHORITY","causes":["Plan contains refactor.model_repair without exact supported model_profile in policy","Policy, plan, suite, or project inventories drifted after HMAC grant issuance","Trust file, lock file, or grants.sqlite sidecar is a symlink, hardlinked, or world/group-readable"],"code":"GITEV-POLICY-001","doNot":["Do not reuse grants across modified model profiles or weakened policy scopes","Do not disable O_NOFOLLOW, mode 0600, or hardlink ownership checks"],"meaning":"GitEv refused execution because LocalPolicy, model_profile, lock/trust/SQLite permissions, or operator HMAC grant binding failed closed.","owner":"service:semcod.gitev","relatedEventTypes":["validation_failed","error_raised"],"remediation":["Recompute plan and policy including required model_profile and obtain a fresh operator grant","Ensure private 0700 state directories and 0600 regular single-link files outside project/suite/output trees","For --central mode run under dedicated gitev-executor UID against gitev-operator broker socket"],"schema":"wellmanifest.logs/error/v1","severity":"ERROR","title":"Execution policy, model_profile, or cryptographic grant ledger rejected","verification":["PYTHONPATH=semcod/gitev:semcod/uriops pytest -q semcod/gitev/tests/test_model_authorization.py semcod/gitev/tests/test_rc5_security.py"],"version":1}
```

## Situation

GitEv refused execution because LocalPolicy, model_profile, lock/trust/SQLite permissions, or operator HMAC grant binding failed closed.

## Meaning

`GITEV-POLICY-001` indicates a fail-closed stop recorded by `semcod/gitev` verification or runtime gates. Upstream execution must not continue or authorize publication until the underlying condition is resolved cleanly.

## Safe resolution

1. Recompute plan and policy including required model_profile and obtain a fresh operator grant
2. Ensure private 0700 state directories and 0600 regular single-link files outside project/suite/output trees

## Verification

Run the declared commands in `verification` inside the clean repository environment and confirm exit status and evidence digests before retrying downstream steps.

## Do not

Do not suppress fail-closed exits, loosen cryptographic or filesystem checks, or promote unverified outputs.

## Related events

Associated stream event types: `validation_failed`.
