# GITEV-CONTAINER-001: Container engine, rootless isolation, or digest-pinned Python image unavailable

## Error DSL

```log-error-dsl
{"category":"RUNTIME","causes":["Podman CLI is missing from host PATH or rootless security mode is disabled","Approved digest-pinned Python container image is absent from local storage","Container daemon probe or hardened sandbox self-check failed"],"code":"GITEV-CONTAINER-001","doNot":["Do not pass --pull=always or unpinned floating image tags","Do not run container tests as privileged root or disable network=none"],"meaning":"GitEv cannot execute bounded sandbox tests offline under --pull=never because Podman/Docker rootless capabilities or an approved digest-pinned image with a python entrypoint are unavailable.","owner":"service:semcod.gitev","relatedEventTypes":["validation_failed","error_raised"],"remediation":["Run gitev.container_runtime.probe and scripts/podman_qualify.py to identify the failing check","Install rootless Podman or configure Docker with a preloaded approved python@sha256 image","Keep execution_authorized and production_ready false until smoke_pass succeeds cleanly"],"schema":"wellmanifest.logs/error/v1","severity":"ERROR","title":"Container engine, rootless isolation, or digest-pinned Python image unavailable","verification":["PYTHONPATH=semcod/gitev:semcod/uriops python3 scripts/podman_qualify.py --image \"$APPROVED_IMAGE_DIGEST\" --out podman-report.json","python3 -c \"from gitev.container_runtime import probe; print(probe('docker'))\""],"version":1}
```

## Situation

GitEv cannot execute bounded sandbox tests offline under --pull=never because Podman/Docker rootless capabilities or an approved digest-pinned image with a python entrypoint are unavailable.

## Meaning

`GITEV-CONTAINER-001` indicates a fail-closed stop recorded by `semcod/gitev` verification or runtime gates. Upstream execution must not continue or authorize publication until the underlying condition is resolved cleanly.

## Safe resolution

1. Run gitev.container_runtime.probe and scripts/podman_qualify.py to identify the failing check
2. Install rootless Podman or configure Docker with a preloaded approved python@sha256 image

## Verification

Run the declared commands in `verification` inside the clean repository environment and confirm exit status and evidence digests before retrying downstream steps.

## Do not

Do not suppress fail-closed exits, loosen cryptographic or filesystem checks, or promote unverified outputs.

## Related events

Associated stream event types: `validation_failed, error_raised`.
