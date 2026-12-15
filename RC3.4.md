# RC3.4 Ollama smoke qualification

Run `make qualify-ollama OLLAMA_REPORT=/absolute/new/report.json` after installing the workspace and provisioning d1:3b, qwen3:4b and qwen3:8b locally. Optional OLLAMA_PORT defaults to 11434. No model downloads. Existing report files are not overwritten.

Uses existing D1 selector and Qwen streaming adapter on synthetic regression evidence and synthetic Python source. Validates each proposed patch using existing typed patch validation and compares AST with a fixed expected implementation. Never executes generated code. Reports wall time and available backend metrics. Model tags are checked before and after, not cryptographically attested. A successful smoke test is review_only, not production authorization. No VRAM measurement or authenticated executor E2E yet.

Three injected-adapter tests passed; actual local HTTP discovery failed with URLError. Native qualification remains blocked. No full regression run.
