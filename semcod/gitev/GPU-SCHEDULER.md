# GPU-aware placement (preview)

Consumes v0.68 worker snapshots and a JSON array of jobs, e.g.
`[{"id":"decision-1","model":"d1:3b","required_mib":4096}]`.

Run `gitev-gpu-schedule --jobs model-jobs.json --workers workers.json --epoch "$REGISTRY_EPOCH" --now "$(date +%s)"`.

Memory budgets are operator estimates including weights, KV cache and overhead. Placement uses best fit on a single GPU, accounting for slots and planned memory allocations within one batch. Unknown models, stale observations and insufficient capacity remain pending. No CPU fallback, loaded-model detection, real reservation, authentication or dispatch. Ollama model availability is host-wide, not proof of GPU placement. Use only as advisory data.
