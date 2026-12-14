# Content-addressed symbol cache (v0.40 workspace)

`gitev-benchmark --root ~/github --org semcod --all-refs --workers 8 --cache ~/gitev-runtime/history.sqlite`

The existing commit cache now shares a SQLite `ast_symbols` table across repositories. Keys are SHA-256 of decoded source text plus parser version (including Python version). Values are symbol names and AST dumps, not serialized executable AST objects. Per-worker pending entries are reused in memory and flushed with commit results. `ast_hits` and `ast_misses` are reported per repository; warm commit hits do not invoke the symbol cache. Concurrent workers can parse identical content before either flushes. Existing commit cache entries are compatible and do not backfill symbol entries. No raw Git blob cache or duplicate-code report is implemented yet. Use a trusted local database; AST dumps may contain sensitive literals. No eviction is implemented. Shallow/replace repositories retain existing bypass behavior.

Tests: `PYTHONPATH=.:../uriops python -m pytest -q tests` from semcod/gitev.
