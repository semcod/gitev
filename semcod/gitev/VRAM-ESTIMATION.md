# VRAM estimation (advisory)
Supply trusted model metadata in bytes and dimensions. For conventional transformer KV caches, estimate weights plus layers * KV heads * (key dimension + value dimension) * bytes per element * context tokens * parallel sequences. Add runtime allowance (default 512 MiB) and 20% margin. Explicit required_mib overrides estimation. This is not a measured peak or a hardware reservation. Sliding-window, hybrid architectures, quantized cache overhead and unified memory require separate models. No automatic metadata discovery or telemetry calibration yet.

Run `gitev-vram-estimate --jobs examples/vram-jobs.json --profiles examples/vram-profiles.json` and pass the resulting JSON to `gitev-gpu-schedule --jobs`. Example metadata is synthetic.
