# Model-aware batching v0.92

`gitev-model-batch --jobs jobs.json --max-batch 8 --warm-model d1:2b`

Jobs retain the GPU scheduler fields id, model and required_mib, with optional depends_on (job IDs). Each batch contains only jobs whose prerequisites occur in earlier batches. A consumer must wait for successful completion of prerequisites, not merely dispatch. The planner prefers the previous model, then warm models, then larger ready groups. It rejects cycles and unknown dependencies. This is advisory ordering, not a GPU reservation or runtime executor. Run the existing GPU scheduler separately for each batch with fresh observations. No measured inference speedup is claimed.
