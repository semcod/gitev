# GITEV-OLLAMA-001: Local Ollama endpoint missing required models or rejecting chat strategy selection

## Error DSL

```log-error-dsl
{"category":"TRANSPORT","causes":["Local Ollama /api/tags does not contain all of d1:3b, qwen3:4b, and qwen3:8b","Installed d1:3b model declares decision/vision capability only and returns HTTP 400 on /api/chat","Ollama HTTP proxy or upstream daemon is unreachable on loopback port 11434"],"code":"GITEV-OLLAMA-001","doNot":["Do not download models automatically inside qualification runs","Do not weaken ollama_runtime.py budget, allowlist, or epoch guards"],"meaning":"GitEv failed closed while contacting local Ollama because required qwen3:4b or qwen3:8b models were absent or the installed d1:3b build rejected /api/chat.","owner":"service:semcod.gitev","relatedEventTypes":["validation_failed","error_raised"],"remediation":["Query http://127.0.0.1:11434/api/tags and inspect model capabilities before running qualify-ollama","Provision verified local d1:3b, qwen3:4b, and qwen3:8b models or route d1:3b via compatible endpoint","Rely on deterministic refactoring recipes rather than fallback unapproved endpoints"],"schema":"wellmanifest.logs/error/v1","severity":"WARNING","title":"Local Ollama endpoint missing required models or rejecting chat strategy selection","verification":["PYTHONPATH=scripts:semcod/gitev:semcod/uriops python3 scripts/ollama_qualify.py --port 11434 --out ollama-report.json"],"version":1}
```

## Situation

GitEv failed closed while contacting local Ollama because required qwen3:4b or qwen3:8b models were absent or the installed d1:3b build rejected /api/chat.

## Meaning

`GITEV-OLLAMA-001` indicates a fail-closed stop recorded by `semcod/gitev` verification or runtime gates. Upstream execution must not continue or authorize publication until the underlying condition is resolved cleanly.

## Safe resolution

1. Query http://127.0.0.1:11434/api/tags and inspect model capabilities before running qualify-ollama
2. Provision verified local d1:3b, qwen3:4b, and qwen3:8b models or route d1:3b via compatible endpoint

## Verification

Run the declared commands in `verification` inside the clean repository environment and confirm exit status and evidence digests before retrying downstream steps.

## Do not

Do not suppress fail-closed exits, loosen cryptographic or filesystem checks, or promote unverified outputs.

## Related events

Associated stream event types: `validation_failed, error_raised`.
