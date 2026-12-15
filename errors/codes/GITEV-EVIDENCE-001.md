# GITEV-EVIDENCE-001: Authenticated release evidence or replay nonce verification blocked

## Error DSL

```log-error-dsl
{"category":"SAFETY","causes":["Manifest SHA-256 or registry_epoch does not match the signed challenge","Artifact bytes were altered after signing or contain an invalid PASS status","Challenge nonce was already consumed in the SQLite replay ledger or sensor lacks scope"],"code":"GITEV-EVIDENCE-001","doNot":["Do not bypass nonce replay protection or convert unverified local reports into PASS","Do not treat review_only output as production publication authorization"],"meaning":"GitEv blocked release review because signed evidence envelopes, manifest digests, registry epochs, sensor scopes, or SQLite replay nonces failed verification.","owner":"semcod/gitev","relatedEventTypes":["validation_failed","gitev.qualification_blocked"],"remediation":["Inspect blockers returned by gitev.release_evidence.review_authenticated","Generate a fresh 64-hex challenge nonce and recompute release-manifest digests before re-signing","Verify sensor key trust configuration and allowed check scopes in release_gate.REQUIRED"],"schema":"wellmanifest.logs/error/v1","severity":"ERROR","title":"Authenticated release evidence or replay nonce verification blocked","verification":["PYTHONPATH=semcod/gitev:semcod/uriops pytest -q semcod/gitev/tests/test_release_evidence.py"],"version":1}
```

## Situation

GitEv blocked release review because signed evidence envelopes, manifest digests, registry epochs, sensor scopes, or SQLite replay nonces failed verification.

## Meaning

`GITEV-EVIDENCE-001` indicates a fail-closed stop recorded by `semcod/gitev` verification or runtime gates. Upstream execution must not continue or authorize publication until the underlying condition is resolved cleanly.

## Safe resolution

1. Inspect blockers returned by gitev.release_evidence.review_authenticated
2. Generate a fresh 64-hex challenge nonce and recompute release-manifest digests before re-signing

## Verification

Run the declared commands in `verification` inside the clean repository environment and confirm exit status and evidence digests before retrying downstream steps.

## Do not

Do not suppress fail-closed exits, loosen cryptographic or filesystem checks, or promote unverified outputs.

## Related events

Associated stream event types: `validation_failed, gitev.qualification_blocked`.
