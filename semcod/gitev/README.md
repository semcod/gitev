# SDLC Evolution 0.1.0
Python 3.10+, Git. No runtime Python dependencies.

    pip install .
    gitev --org semcod --repos ./semcod-cache --out ./report
    gitev --repos ./existing-clones --out ./report --all-refs

Default: full non-merge history reachable from HEAD, non-fork/non-archived repositories when discovering an organization. Optional GITHUB_TOKEN for API discovery; private Git cloning requires separately configured Git credentials. Use a dedicated cache: existing clones are fast-forwarded. No source code is executed.

Outputs: report.json, events.jsonl, hotspots.csv. Python AST changes ignore comments and formatting; other languages are file-level only. Initial creation and deletion count as changes. Rename detection is per commit, not persistent identity. Co-change edges require support >=3, Jaccard >=0.5 and lift >1. Large commits (>100 entities) are excluded from pair mining. Blast growth compares mean affected file count between first and second halves of an entity's history. Thresholds are exploratory, not validated. Candidate connected components are review suggestions, not proof of extractability. Cross-repository temporal coupling, dependency graph, clone detection, persistent caching and Planfile export are future work. No live semcod history was accessible in the build environment; tests use synthetic Git history.

## Local decision model (0.3.0)

Install Ollama separately and ensure `ollama show d1:3b` succeeds. The model tag is configurable; this package does not distribute model weights or assume the tag is publicly available. Start `ollama serve` if needed. The CLI calls the local `/api/chat` endpoint by default, using structured JSON and temperature 0. No source bodies are sent, only statistical evidence and entity names. Use `--no-llm` for statistical-only mode, `--model` to override, and `--decision-limit` to cap calls (default 30). Results are in `decisions.json`. Extraction proposals remain advisory and require additional evidence. Policy DSL conformance and Planfile generation are not implemented yet. Tests mock Ollama; live model quality is unverified.

## Release with Goal

Install `pip install -e ".[release]"`, then run `make test`, `goal config validate`, `make release-preview`, and `make release` after review. Goal may commit, push, tag and publish. Configure your own PyPI credentials. Policy DSL integration remains pending.

## v0.4.0 policy gate
The local Python gate records missing independent evidence and a SHA-256 digest of the input. All decisions remain advisory. Extraction is deliberately blocked pending independent dependency, lifecycle, cost and contract validators. `policies/extraction.policy` is a proposed Wellmanifest profile, not yet executed or conformance-tested against the upstream engine. Goal release configuration is retained.

## v0.5.0: persistent hypothesis observations

LLM-enabled scans append distinct decision snapshots to `hypotheses.sqlite3` in the output directory. Reuse that directory across scans. Hypothesis identity is the entity and proposed action, not semantic equivalence. Missing evidence is recorded as validation gaps, not proof against a hypothesis. Read snapshots with `from gitev.registry import history; history('report/hypotheses.sqlite3')`. The registry is local and advisory; no execution is authorized. Native Policy DSL integration remains pending.

## 0.6.0 falsification
Extraction proposals distinguish missing evidence from explicit counterevidence.
Trusted fact producers may supply boolean generated_code, one_time_migration,
and external_coupling_high. The scanner does not yet infer these flags.
A concentrated monthly burst triggers review, not rejection. No proposal is
execution-authorized. Native Wellmanifest interpreter integration remains pending.

## Governance preparation
See [adoption guide](docs/governance-adoption.md). This checkout is not yet adopted.

Sensor policy draft: [docs/sensor-policy.md](docs/sensor-policy.md).

## Local Qwen3 streaming observer (0.6.10.dev0)

Run `gitev-stream --prompt prompt.txt --events /tmp/gitev-live.jsonl --trace repair-001` alongside `gitev-tui --events /tmp/gitev-live.jsonl --trace repair-001`.
Requires local Ollama with qwen3:4b (or --model qwen3:8b). Default events contain metrics only. Optional --show-content persists raw bounded previews, potentially containing secrets; use a private event file and sanitized prompts. This command never applies patches or grants authority. The streaming adapter is tested with simulated HTTP responses, not a live model. It is not yet wired to automatic repair or URIBus.
