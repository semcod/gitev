# Code2Logic export bridge (preview)
Upstream semcod/code2logic pyproject declares code2logic 1.0.51. Its CLI supports `code2logic PROJECT -f json --function-logic functions.json`. The README still uses the code2flow name. The CLI includes update/dependency installation paths; do not invoke automatically in trusted GitEv runtime.

This bridge consumes an explicitly prepared JSON array of records with project, commit, symbol, version and logic fields. The logic field must be extracted from the upstream function representation by an operator; native export schema mapping is not yet implemented. Matching is exact canonical JSON equality within the same producer version, not semantic equivalence. No code execution, registry mutation or LLM calls. Commit references are not verified. Use only approved exports; do not include secrets.

`python -m gitev.logic_bridge --records records.json`
