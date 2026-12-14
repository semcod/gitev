# Sensor preview
Use trusted, preloaded Python image pinned by digest. Run on isolated Docker host; containers are not a complete security boundary. Do not mount secrets. Source and target snapshots should be immutable worktree copies. Run separately for source and target before/after; integration tests remain future work.

`gitev-sensors --before ./baseline --after ./candidate --image python@sha256:<digest> --out ./reports/sensors`

Events are printed as JSON lines at probe start and completion, not live subprocess output. Logs are local and may contain sensitive data; review/redact before sending to models. The diff is advisory, never authorization. No model is invoked. Docker execution is mocked in tests; no Docker available in build environment. Only syntax and unittest probes implemented. A passing test suite is not proof of semantic equivalence. Timeout cleanup and bounded streaming capture require further work before unattended execution.
