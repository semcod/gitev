# Runtime Preview 2

`gitev start --config runtime.json --plan plan.json --suite independent-tests --roots roots.json --image IMAGE@sha256:DIGEST --trusted-local --export --gif`

Foreground execution, exactly two configured org/repo projects. Requires a precompiled plan matching the sandbox registry revision, independent trusted tests, a local digest-pinned image and working container engine. Optional `--model-repair-file org/repo/file.py --model-port 11434` enables existing fixed D1/Qwen3 repair. No automatic publication. Existing `gitev-live-refactor --session PATH` can inspect a session separately. Export errors are reported independently. No automatic TUI launch, cancellation, arbitrary model selection or native engine qualification yet.
