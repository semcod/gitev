# VRAM calibration (v0.94)

Import externally measured absolute peak MiB into a local SQLite ledger. Match model name, model digest, device, runtime, context and parallelism exactly. The budget is max(previous estimate, ceil(max observed peak * 1.2)). No automatic GPU sampling or authentication is provided. Use a dedicated GPU and trusted measurements; device-wide peaks may include unrelated workloads. Output is compatible with the existing advisory GPU scheduler, but that scheduler does not enforce the calibration device identity. Do not treat this as hardware reservation.

CLI: `gitev-vram-calibrate --db vram.sqlite --jobs jobs.json --profiles profiles.json --observations samples.json`

Jobs require model_digest, device, runtime, context_tokens and optionally parallel (default 1). Samples require the same identity fields plus unique id and positive peak_mib. Repeated identical sample IDs are deduplicated; conflicting IDs fail. Missing observations preserve the estimate.
