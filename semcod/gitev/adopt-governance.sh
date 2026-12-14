#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha=${NEW_PROJECT_SHA:?Set reviewed published new-project commit SHA}
printf '%s\n' "$sha" | grep -Eq '^[0-9a-f]{40}$' || exit 2
command -v goal >/dev/null
command -v wellman >/dev/null
git rev-parse --show-toplevel >/dev/null
goal governance adopt --target-root "$PWD" --source-revision "$sha" --check
wellman adopt auto --profile domain-pack --standard wellmanifest/nl-dsl-llm --standard wellmanifest/llm --standard wellmanifest/twin-lifecycle --standard wellmanifest/product-lifecycle --standard wellmanifest/legal-lifecycle --dry-run --json
if [ "${1:-}" != --apply ]; then exit 0; fi
goal governance adopt --target-root "$PWD" --source-revision "$sha"
wellman adopt auto --profile domain-pack --standard wellmanifest/nl-dsl-llm --standard wellmanifest/llm --standard wellmanifest/twin-lifecycle --standard wellmanifest/product-lifecycle --standard wellmanifest/legal-lifecycle
wellman check --json
./project/governance-check.sh
