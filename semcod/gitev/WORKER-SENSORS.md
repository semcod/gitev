# Worker sensors v0.68

Run `gitev-worker-observe --root ~/github --org semcod --id cpu-01 --epoch "$REV" --slots 4 --busy 0 > workers.json`.
The output is directly compatible with gitev-worker-schedule. Epoch and slot occupancy are operator declarations, not verified measurements. Linux MemAvailable is host-level, not a cgroup quota. GPU and Ollama observations are raw CLI output or null. Docker/Podman flags indicate CLI presence only. No network publication or execution authority is provided.
