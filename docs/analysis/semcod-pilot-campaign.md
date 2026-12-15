---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "semcod-pilot-campaign",
  "kind": "analysis",
  "version": 2,
  "title": "Fleet duplication scan and live Docker/Ollama pilot refactoring campaign across semcod repositories",
  "status": "accepted",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-15",
  "updated": "2026-12-15",
  "review_after": "2027-03-15",
  "source_revision": "b04bd5a6fa94c55878e26c55cdfa5bd8a0b81d17",
  "affected_repositories": [
    "semcod/gitev"
  ],
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/gitev/duplication.py",
    "repo://semcod/gitev/semcod/gitev/gitev/recipe_execute.py",
    "repo://semcod/gitev/semcod/gitev/gitev/model_repair.py",
    "repo://semcod/gitev/semcod/gitev/gitev/model_authorization.py",
    "receipt:fleet-duplication-summary:.subactor/recovery/semcod-pilot-campaign/fleet-duplication-summary.json",
    "receipt:pilot-1:45a494d9410f4d7d845780427c253bf3",
    "receipt:pilot-2:5f2ce6778fff42d8a72577633afd0bcb",
    "receipt:pilot-3:fd24f3dd27b54d9bb667b2427aadb2c5",
    "receipt:pilot-4:95decabae8af4083a693725e39fa93e9",
    "receipt:pilot-5:ff68f61b6ce042ad84fa2e6c96ff7ed2",
    "receipt:pilot-6:ce52fa5cb57a4ff6b2e4900d3a92d492",
    "https://github.com/semcod/gitev/pull/35",
    "https://github.com/semcod/gitev/pull/36",
    "https://github.com/semcod/gitev/pull/37",
    "https://github.com/semcod/gitev/pull/38"
  ]
}
---

# Analiza: Fleet duplication scan and live Docker/Ollama pilot refactoring campaign across semcod repositories

<!-- docs:section question -->
## Question

Can `semcod/gitev` detect cross-repository duplication at fleet scale across `/home/tom/github/semcod/*` and execute end-to-end bounded cross-repository refactoring (AST extraction, registry refresh, live `d1:3b` advisory selection, live `qwen3:4b` typed patch generation, Docker `--network=none` integration differential testing, rollback/commit fencing, and 4-pane replay GIF export) across diverse real `semcod/*` project pairs without mutating any original source repository?

<!-- docs:section scope -->
## Scope

- Target engine revision: `semcod/gitev` `main` up to `b04bd5a6fa94c55878e26c55cdfa5bd8a0b81d17` plus open `ticket-038` (`df5fa6b2d228608f3300630c1442e053e3652a9d`), using digest-pinned container image `python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` and host Ollama/OQLLM endpoint `http://127.0.0.1:11434` (`d1:3b` via `/v1/systemone`, `qwen2.5-coder:3b` for v2 pilots `#5`–`#6`, historical `qwen3:4b` for v1 pilots `#1`–`#4`).
- Benchmark 0: full fleet duplication scan (`gitev.duplication.analyze(Path('/home/tom/github'), 'semcod')`).
- Six live cross-repository refactoring pilots on isolated workspace copies inside `.subactor/recovery/`:
  1. Pilot #1: `semcod/code2flow` -> `semcod/code2graph`
  2. Pilot #2: `semcod/usbc` -> `semcod/fixop`
  3. Pilot #3: `semcod/content` -> `semcod/portalmenu`
  4. Pilot #4: `semcod/retire` -> `semcod/content`
  5. Pilot #5 (`v2`, strictly `d1:3b` + `qwen2.5-coder:3b`): `semcod/bottlenecks` -> `semcod/pentests`
  6. Pilot #6 (`v2`, strictly `d1:3b` + `qwen2.5-coder:3b`): `semcod/monag` -> `semcod/portalhub`
- All eleven upstream local checkouts (`code2flow`, `code2graph`, `usbc`, `fixop`, `content`, `portalmenu`, `retire`, `bottlenecks`, `pentests`, `monag`, `portalhub`) must remain unmodified (`publication_authorized: false`).

<!-- docs:section method -->
## Method

1. Benchmarked `gitev.duplication.analyze()` across all `semcod/*` repositories on disk before and after implementing single-process per-repo `git cat-file --batch` blob reading (`ticket-035`).
2. Executed real disposable refactoring sessions via `gitev.runtime_launcher` (`--engine docker --trusted-local --export --gif`) with signed operator execution grants (`gitev.operator_grant`), Central Nonce Authority / SQLite replay protection, Docker `--network=none --read-only` test containers, `d1:3b` strategy selection, and `qwen3:4b` typed patch synthesis.
3. Investigated every real failure encountered during pilot execution, fixed each root-cause defect in bounded delivery tickets (`ticket-029` through `ticket-036`), verified regressions via `make check` (`semcod/gitev`, `semcod/uriops`, `scripts`), and re-ran live pilots on clean session workspaces without erasing failed session traces.
4. Recorded `manual-owner-override` receipts in `.subactor/recovery/` for PRs manually merged by the human owner rather than an autonomous Validator App.

<!-- docs:section evidence -->
## Evidence

### 1. Fleet Duplication Scan (Benchmark 0)

- Snapshot saved to `.subactor/recovery/semcod-pilot-campaign/fleet-duplication-summary.json` using `ticket-035` (`git cat-file --batch`, merged via PR `#35`, `0676db0bf5b2baeb835cc56de3f0426f72ac7c63`):
  - Elapsed time: `61.77s` (down from `~130s` prior to batching `git cat-file --batch` per repository)
  - Repositories scanned: `102`
  - Python files analyzed: `8,405` (`8,208` unique contents, `16` parse errors)
  - Cross-repo exact file duplicates: `27`
  - Cross-repo symbol duplicates: `423`
  - Exact parity with unbatched output verified (`FLEET_BATCH_BENCHMARK_EXACT_MATCH`).
- Highest-overlap cross-repository pairs observed in `fleet-duplication-summary.json`:
  - `semcod/llx <-> semcod/prellm`: `166`
  - `semcod/skillm <-> semcod/wup`: `22`
  - `semcod/code2flow <-> semcod/code2llm`: `19`
  - `semcod/code2llm <-> semcod/code2logic`: `12`
  - `semcod/code2graph <-> semcod/code2llm`: `12`
  - `semcod/code2llm <-> semcod/code2toon`: `8`
  - `semcod/koru <-> semcod/wup`: `7`
  - `semcod/koru <-> semcod/skillm`: `6`
  - `semcod/redeploy <-> semcod/swop`: `3`, `semcod/code2logic <-> semcod/rebuild`: `3`, `semcod/code2logic <-> semcod/intent`: `3`, `semcod/algitex <-> semcod/llx`: `3`.

### 2. Live Pilot Results Summary (Docker + `d1:3b` + Local 3B/4B Generators)

| Pilot | Source -> Target | Generator | Passing Session ID | Steps Completed | Tokens (prompt / eval) | LLM Duration | Integration Suite | Final Status | Replay GIF |
|---|---|---|---|---|---:|---:|---|---|---|
| Pilot #1 | `semcod/code2flow` -> `semcod/code2graph` | `qwen3:4b` | `45a494d9410f4d7d845780427c253bf3` | `s1..s13` (13) | `1221` / `96` | `9.63s` | `7/7` PASS | `sandbox_candidate` (`publication_authorized: false`) | Present |
| Pilot #2 | `semcod/usbc` -> `semcod/fixop` | `qwen3:4b` | `5f2ce6778fff42d8a72577633afd0bcb` | `s1..s7` (7) | `3349` / `106` | `44.35s` | `8/8` PASS | `sandbox_candidate` (`publication_authorized: false`) | Present |
| Pilot #3 | `semcod/content` -> `semcod/portalmenu` | `qwen3:4b` | `fd24f3dd27b54d9bb667b2427aadb2c5` | `s1..s5` (5) | `1166` / `109` | `32.61s` | `7/7` PASS | `sandbox_candidate` (`publication_authorized: false`) | `203K` (`1200x720`, 7f) |
| Pilot #4 | `semcod/retire` -> `semcod/content` | `qwen3:4b` | `95decabae8af4083a693725e39fa93e9` | `s1..s5` (5) | `1344` / `100` | `31.82s` | `6/6` PASS | `sandbox_candidate` (`publication_authorized: false`) | `185K` (`1200x720`, 7f) |
| Pilot #5 | `semcod/bottlenecks` -> `semcod/pentests` | `qwen2.5-coder:3b` | `ff68f61b6ce042ad84fa2e6c96ff7ed2` | `s1..s5` (5) | `1347` / `117` | `1.64s` | `5/5` PASS | `sandbox_candidate` (`publication_authorized: false`) | `178K` (`1200x720`, 7f) |
| Pilot #6 | `semcod/monag` -> `semcod/portalhub` | `qwen2.5-coder:3b` | `ce52fa5cb57a4ff6b2e4900d3a92d492` | `s1..s5` (5) | `853` / `111` | `1.47s` | `5/5` PASS | `sandbox_candidate` (`publication_authorized: false`) | `194K` (`1200x720`, 7f) |

### 3. Anomalies Observed & Defects Fixed (`PR #29` – `PR #38`)

- `PR #29` (`b821ce98f373156e42b588a3f6777286e2a779b8`, `ticket-029`): added `/v1/systemone` fallback in `gitev/ollama_runtime.py` when `d1:3b` rejects `/api/chat` (`HTTP 400/502` `"d1:3b" does not support chat`) and structured `PATCH_SCHEMA` response formatting in `gitev/stream.py`.
- `PR #30` (`c3cedad85c3d8b4a65d224fd06dcb63fc51e2bca`, `ticket-030`): recognized `integration` cross-repository sensor in `gitev/sensor_policy.py` facts.
- `PR #31` (`2c2cf081002550f202179369c6837e0da220baa7`, `ticket-031`): passed bounded integration diagnostics and registry symbols into `gitev/model_repair.py`.
- `PR #32` (`ced51185ed95f63f8f7575b68b1c54caf9056856`, `ticket-032`): supported typed pure extraction, relative import rewrites, `relocated_symbols` resolution, and clean duplication scan filtering.
- `PR #33` (`b8c8a2199ca729f9be9ca3ece7778172e14924fc`, `ticket-033`): added `src/`-layout module resolution (`_symbol_module`), PEP 585 annotation handling in pure extraction, and multi-symbol `ImportFrom` splits (`_import_repairs`).
- `PR #34` (`65116b921929de04b618cdf4f742eacc1d2477fb`, `ticket-034`): emitted verbatim `replacement` field in `import_repairs` so 4B models preserve kept siblings without dropping symbols (triggered after Pilot #2).
- `PR #35` (`0676db0bf5b2baeb835cc56de3f0426f72ac7c63`, `ticket-035`): batched blob reads via `git cat-file --batch` (`61.77s` vs `~130s`), added explicit `allow_source_consumer=True` opt-in in `gitev/recipe_execute.py` (needed when extracting `is_loopback` from `content/server.py` and `dsl_for` from `retire/publish.py`), and added top-level `NameError` import-insertion suggestions in `gitev/model_repair.py`.
- `PR #36` (`5d9905b5b79d7294df69fb9f05095e0d1626a4a0`, `ticket-036`): diagnosed during Pilot #3 failure `8fb63bf905854a22b47f054191dd9eaa` (`rolled_back`: `invalid or stale patch`). `llama-server` runs with `-c 4096 -np 2 --context-shift` (effectively `~2048` context slots per request), so passing the full `11,427`-byte `content/src/content/server.py` plus `~3.3 KB` multi-traceback diagnostics before `before_sha256` overflowed `prompt_eval_count: 2050` and truncated the prefix (`instruction` + `before_sha256`). Adding `_prompt_code`, `_bound_changes`, and placing `import_repairs` + `before_sha256` at the prompt tail reduced Pilot #3 prompt tokens to `1,166` while preserving strict `digest(original)` SHA-256 verification.
- `PR #37` (`b04bd5a6fa94c55878e26c55cdfa5bd8a0b81d17`, `ticket-037`): initial `v1` campaign analysis merged by autonomous Validator App (`app/ifuri-validator-agent`).
- `PR #38` (`df5fa6b2d228608f3300630c1442e053e3652a9d`, `ticket-038`, `OPEN` at report time): added cryptographically bound `QWEN25_PROFILE` (`d1:3b` + `qwen2.5-coder:3b`, `1.93 GB` VRAM) in `gitev/model_authorization.py`, forwarded `model_profile['generators']` end-to-end (`executor_policy.py`, `recipe_execute.py`, `model_repair.py`), updated `stream.py`/`advisor.py`/`ollama_runtime.py`/`performance.py`/`typed_patch.py`, and tightened verbatim single-line `import_repairs[0]` instructions so `qwen2.5-coder:3b` generates exact structured patches without emitting surrounding code lines.
- Regression suite verification after `ticket-038` (`make check`): `semcod/gitev` `373 passed, 2 skipped, 8 subtests passed`; `semcod/uriops` `31 passed, 1 skipped`; `scripts` `31 passed`.

### 4. Host Contention Anomaly Preserved on Shared `:11434`

- Before clearing VRAM windows, three failed attempts demonstrated shared-host GPU contention (`8,188 MiB` VRAM shared with background host daemons periodically loading `Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0` at `5.5 GB` or `qwen2.5-coder:3b` via `oqllm_proxy` `:11434`):
  - Pilot #3 attempts `0985500911924a4e8cbbeb404749d569` and `efa2501fd4fc42e4aaf2f348a67b8068`: `D1 REQUEST` timed out at `90.2s` (`INVALID_EVIDENCE_OR_BACKEND_OR_STALE_REGISTRY`).
  - Pilot #4 attempt `7d674cc995674e178095095cf6f57b12`: `D1 RESPONSE qwen3:4b` took `51.1s`, then `qwen3:4b` timed out at `120.1s` with `0` stream bytes (`"error": "timed out"`).
- Waiting for an idle `/api/ps` slot (zero competing models loaded) without touching host services allowed both Pilot #3 (`fd24f3dd27b54d9bb667b2427aadb2c5`, `32.61s`) and Pilot #4 (`95decabae8af4083a693725e39fa93e9`, `31.82s`) to complete on the first uninterrupted run cleanly with full rollback/commit safety.

<!-- docs:section facts -->
## Facts

1. `semcod/gitev` at `5d9905b5b79d7294df69fb9f05095e0d1626a4a0` scanned `102` `semcod/*` repositories (`8,405` Python files) in `61.77s` with exact deterministic parity to unbatched scanning.
2. All six live cross-repository refactoring pilots (`code2flow -> code2graph`, `usbc -> fixop`, `content -> portalmenu`, `retire -> content`, `bottlenecks -> pentests`, `monag -> portalhub`) achieved `status == "sandbox_candidate"` with real Docker `--network=none` test execution, live `d1:3b` `/v1/systemone` routing, live local patch synthesis (`qwen3:4b` in `v1` Pilots #1–#4; strictly `qwen2.5-coder:3b` in `v2` Pilots #5–#6 at `1.47s–1.64s` without touching `qwen3` or `Bielik`), `0` skipped integration assertions (`7/7`, `8/8`, `7/7`, `6/6`, `5/5`, `5/5`), and exported 4-pane replay GIFs.
3. On every failed pilot attempt in `v1` (context-overflow patch rejection `8fb63bf905854a22b47f054191dd9eaa` and GPU-contention timeouts `0985500911924a4e8cbbeb404749d569`, `efa2501fd4fc42e4aaf2f348a67b8068`, `7d674cc995674e178095095cf6f57b12`), `semcod/gitev` failed closed (`status: rolled_back`, `publication_authorized: false`) and restored all candidate repositories cleanly.
4. Both `qwen2.5-coder:3b` (`1.93 GB`) and `d1:3b` (`3.73 GB`) fit concurrently inside `8,188 MiB` host VRAM (`total 5.66 GB`), eliminating cold swap delays when running without competing background models (`1.64s` in Pilot #5, `1.47s` in Pilot #6).
5. All eleven upstream `semcod/*` repositories remained unmodified (`git diff --stat` empty) throughout the campaign.

<!-- docs:section hypotheses -->
## Hypotheses

- Because `llama-server` on the host serves with `-c 4096 -np 2` (2048 tokens per concurrent slot) behind `oqllm_proxy` (`:11434`), any `model_repair` prompt exceeding ~2,000 tokens or contending with 5.5 GB background models is at risk of prefix shift or socket timeout even when Ollama's `model_info` reports a larger theoretical context window.

<!-- docs:section limitations -->
## Limitations

- `publication_authorized` remained `false` in all pilot sessions; production runtime (`v1.0`) remains `BLOCKED` pending `RC5.7` / `RC6` / independent Validator App qualification.
- Merged PRs `#29`–`#36` were completed via human owner override (`tom-sapletta-com`) recorded under `manual-owner-override` receipts; PR `#37` was merged autonomously by `app/ifuri-validator-agent`.
- Pilots #1–#6 cover Python `src/` and flat packages; cross-language or multi-file cascaded model repairs (`attempts: 1`, single-file repair contract) remain out of scope of the fixed model profiles.

<!-- docs:section recommendations -->
## Recommendations

1. Isolate qualification/pilot Ollama traffic on a dedicated single-slot GPU instance (or coordinate VRAM reservation via `oqllm_proxy`) before running automated fleet-wide model-repair batches to prevent `Bielik`/`qwen2.5-coder` background eviction timeouts.
2. Keep `model_repair` prompts strictly bounded under ~1,700 tokens (`_prompt_code`, `_bound_changes`) for 4B-class local generators rather than expanding context windows implicitly.
3. Complete `RC5.7` (Supply Chain & CVE Qualification) and independent Validator App gating before enabling autonomous publication or merging of refactored `semcod/*` candidates.
