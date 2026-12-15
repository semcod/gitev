# GITEV-SUPPLY-001: Python supply chain inventory lacks external CVE, SPDX, or wheelhouse proof

## Error DSL

```log-error-dsl
{"category":"DEPENDENCY","causes":["scripts/python_supply.py intentionally gates release qualification until CVE/SPDX checks are supplied","Installed distributions contain duplicate canonical names or unsatisfied active requirement specifiers"],"code":"GITEV-SUPPLY-001","doNot":["Do not ignore exit code 1 from scripts/python_supply.py as a passing release gate"],"meaning":"GitEv emitted a CycloneDX 1.5 environment inventory but exited non-zero because CVE vulnerability scanning, SPDX license verification, and wheelhouse hashes remain unverified.","owner":"service:semcod.gitev","relatedEventTypes":["validation_failed","error_raised"],"remediation":["Inspect findings and bomFormat components in python-supply.json","Run an independently approved offline pip-audit/OSV and SPDX license verification pass in a clean venv"],"schema":"wellmanifest.logs/error/v1","severity":"WARNING","title":"Python supply chain inventory lacks external CVE, SPDX, or wheelhouse proof","verification":["PYTHONPATH=scripts python3 scripts/python_supply.py --out python-supply.json"],"version":1}
```

## Situation

GitEv emitted a CycloneDX 1.5 environment inventory but exited non-zero because CVE vulnerability scanning, SPDX license verification, and wheelhouse hashes remain unverified.

## Meaning

`GITEV-SUPPLY-001` indicates a fail-closed stop recorded by `semcod/gitev` verification or runtime gates. Upstream execution must not continue or authorize publication until the underlying condition is resolved cleanly.

## Safe resolution

1. Inspect findings and bomFormat components in python-supply.json
2. Run an independently approved offline pip-audit/OSV and SPDX license verification pass in a clean venv

## Verification

Run the declared commands in `verification` inside the clean repository environment and confirm exit status and evidence digests before retrying downstream steps.

## Do not

Do not suppress fail-closed exits, loosen cryptographic or filesystem checks, or promote unverified outputs.

## Related events

Associated stream event types: `validation_failed, error_raised`.
