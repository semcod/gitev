# Parallel repository analysis (workspace v0.39)

`gitev-benchmark --root ~/github --org semcod --workers 4 --cache ~/gitev-runtime/history.sqlite --all-refs`.

The default is one worker; 1-32 are accepted. Each worker reads one repository and opens its own SQLite connection. Results are collected in sorted repository order before aggregation. SQLite serializes writes; a database error is reported per repository and prevents a complete-history result. Connections close even on exceptions. Do not modify repositories during scanning. Use a trusted local cache on a local filesystem. No speedup is claimed without measurement. This is thread-based concurrency, not distributed execution; AST parsing remains subject to the Python GIL.

Next: content-addressed blob/AST cache, resource telemetry, and real organization benchmark.
