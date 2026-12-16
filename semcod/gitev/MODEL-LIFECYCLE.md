# Model lifecycle (advisory)
Use `gitev-model-lifecycle --batches model-batches.json --owned d1:2b --warm d1:2b`. Active and non-owned models are protected. Retention is estimated from batch distance, not measured time. No Ollama calls or eviction are performed. Recheck ownership and active sessions before any future execution.
