# Cross-organization reuse lookup (preview)

Reuse the generated URIOps snapshot, not a second registry. Refresh outside the scanned root before CI lookup:

```sh
python -m uriops.refresh --root ~/github --out ~/gitev-runtime/registry
REV=$(jq -r .revision ~/gitev-runtime/registry/current.json)
gitev-reuse-search --root ~/github --registry ~/gitev-runtime/registry/current.json --revision "$REV" --scope scope://github.com/semcod/gitev --scope scope://github.com/semcod/uriops --query parse
```

Exact scope filtering, case-insensitive substring search or exact AST/body fingerprint. At most four results; total reports truncation. Symbols use advisory capability URNs, manifest operations use discovered URIs. TOON-style projection and GBNF are advisory artifacts, not validated against native parsers. No execution rights, no semantic equivalence, no external PyPI lookup. Registry freshness is checked before and after lookup. Snapshot and workspace must be trusted and stable. Existing URI discovery limitations apply. Python 3.11+ required by URIOps.
