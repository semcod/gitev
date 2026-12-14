# Loaded-model affinity (v0.81)

Worker observation now includes `ollama ps` as `ollama_loaded_observation`.
The GPU scheduler prefers eligible hosts with the requested model loaded,
then applies the existing best-fit VRAM ranking. Missing observations do not
prevent cold placement. Full declared VRAM is still reserved conservatively.
Host affinity does not establish GPU residency, model identity by digest,
or actual hardware reservation. No execution authorization is granted.
Duplicate worker IDs are rejected even when observations are stale.

Run `gitev-worker-observe` and `gitev-gpu-schedule` as before.
