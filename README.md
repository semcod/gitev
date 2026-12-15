# GitEv workspace preview
Independent source trees: semcod/gitev, semcod/uriops, wellmanifest/decision-lifecycle (draft). Registry is discovery only; directory identities are inferred from index paths, not verified Git remotes. Root files go into _workspace. No endpoint is authorized. repositories.lock is an unresolved dependency manifest; bootstrap refuses to clone until all revisions are pinned.

Run tests: `make test`. Python 3.11 recommended.

## Static discovery preview (URIOps 0.3.1.dev0)
Python 3.11+ is required for tomllib. Run:

    PYTHONPATH=semcod/uriops python -m uriops.discovery --root . --out registry-preview

Use a fresh output directory for each scan (old per-repository files are not removed).
This scans local org/repo directories, not GitHub or Git objects. Repository identity
is unverified. Python scripts, Node scripts and OpenAPI JSON methods are candidates;
Docker/Compose files are environment markers only. No imports, execution, or network.
The preview is not a canonical Wellmanifest registry and grants no authority.
Existing discovery indexes are preserved. Native compiler, qualification, scope
verification, D1 and URIBus integration remain pending. Do not expose private manifests
or discovered labels to models before redaction and qualification.

## CI registry refresh preview
Run `make ci` to refresh discovery before and after tests. The snapshot is atomically replaced, and additions, removals and changed manifest records are reported. Use a dedicated output directory outside the workspace (`REGISTRY_OUT`). This prototype performs a full manifest scan, not incremental Git indexing. Serialize writers externally; a failed refresh must block downstream decisions. Source-only changes, Git identity, qualification, URIBus and canonical registry compilation remain pending. A snapshot is discovery only, never execution authority.

## Registry epoch preview (URIOps 0.3.3.dev0)

`make registry-refresh` now fingerprints visible regular files in each project,
including uncommitted changes, and records local Git HEAD and matching origin
identity. It serializes refresh writers with POSIX flock and checks inventory
before and after discovery. `uriops.epoch.validate_epoch(snapshot, revision,
root)` rejects stale revisions, changed workspaces and digest drift; it grants
no execution authority. This is an advisory guard, not atomic execution admission.
Hidden directories and common build/vendor directories are excluded; no remote
ownership verification or incremental cache is implemented. Use a trusted local
workspace. A failed refresh must block downstream execution.

## URIOps 0.3.4.dev0: incremental discovery
Refresh fingerprints all included files twice but parses manifests only for changed projects. The previous snapshot is reused only when its digest and generator source fingerprint match. Reserved top-level registry, registry-preview and federation directories are excluded. This is a local discovery cache, not a signed registry or execution authorization. Repository moves are detected as additions/removals, not semantic lineage. CI must stop on refresh failure. Full hashing, external dependencies and immutable execution snapshots remain open.

## 0.3.5.dev0: repository lineage
`uriops-refresh` now indexes top-level Python functions and class methods without importing code. The returned `lineage` compares consecutive compatible snapshots using unique exact AST fingerprints and signature hashes. Cross-project matches are hypotheses only; no alias or execution is authorized. Multiple destinations yield a split candidate. Copies and ambiguous duplicates are excluded. Syntax errors suppress lineage inference and are reported separately; discovery is not qualification. First refresh after upgrade establishes a baseline. No historical replay or persistent lineage journal yet. Capture refresh output in CI for audit.

## 0.3.6.dev0 - capability lineage projection
Refresh now emits `capabilities` in current.json. Unchanged symbols retain their
provisional URN; exact cross-repository moves link a candidate predecessor but
never inherit execution authority. Changed bodies receive new provisional URNs.
The projection is covered by the registry revision. It is not a canonical
Wellmanifest registry or a durable migration ledger. A compiler change resets
cache and lineage baseline. No automatic aliases or semantic equivalence claims.

## URIOps 0.3.7.dev0
Refresh now emits `impact.projects` using reverse transitive local Python distribution dependencies from pyproject.toml, including optional dependencies and removed edges. `complete=false` is intentional: imports, dynamic dependencies and non-Python contracts are not fully resolved. No execution authority is granted. Full CI tests remain mandatory.

## 0.3.8.dev0: static import evidence
Registry refresh combines declared distribution dependencies with absolute Python imports resolved against local flat/src layouts. Evidence records consumer, provider, file, line and module. Ambiguous providers are all retained; parse errors mark unknown projects. No discovered code is executed. This is advisory, not a complete import resolver: relative/dynamic imports, custom package layouts and external dependencies are not resolved. Import scanning currently runs on every refresh. Native Grimp/Code2LLM integration and semantic fingerprints remain pending.

### URIOps 0.3.9.dev0
`uriops-refresh` reports `lineage.structural_candidates` for unique Python function bodies with matching signatures and changed locations, including renamed functions. This is structural evidence, not semantic equivalence. No automatic aliases or execution. Code2Logic integration remains pending.

## Live CI observer preview

Run in two terminals from workspace root:

```sh
PYTHONPATH=semcod/gitev python -m gitev.tui --events /tmp/gitev-live.jsonl --trace ci-001
PYTHONPATH=semcod/gitev:semcod/uriops python -m gitev.live --root . --out /tmp/gitev-registry --events /tmp/gitev-live.jsonl --trace ci-001
```

Use a fresh private event path per run. Optional `--target target.json` accepts a declared architecture with `projects` (list of org/repo strings) and `edges` (consumer/provider pairs). This is a local display projection, not a canonical URIBus contract. CI emits actual refresh and test status, not raw logs or model calls. Grapholog integration is pending.

## Decision observation (GitEv 0.6.9.dev0)

Use the existing native advisor with an opt-in presentation adapter:

```python
from gitev.advisor import native_advisor
from gitev.live import Events
from gitev.observe import observed_advise

# store, registry and access_context are supplied by the existing URTLog runtime.
proposal = observed_advise(records, 'import', 'py311',
    native_advisor(store, registry), access_context,
    Events('/tmp/gitev-live.jsonl', 'repair-001'))
```

Run `gitev-tui --events /tmp/gitev-live.jsonl --trace repair-001` in another terminal.
Only allowlisted choice values are projected; raw prompts, context, exception details
and arbitrary model output are not copied. The local gate is not native Policy DSL.
No execution authority is granted. Tests use an injected backend, not a live model.

## Refactoring animation (0.6.11.dev0)

`gitev-animation --source /path/org/source --target /path/org/target --record /tmp/migration.jsonl`

Read-only polling observer. Displays file and Python symbol changes in two columns.
Use a new recording outside both trees. Replay: `gitev-animation --replay /tmp/migration.jsonl`.
Space pauses display, arrows navigate frames or scroll, +/- changes interval, q exits.
Exact hash matches are migration candidates, not proof of semantic equivalence.
Polling can miss intermediate states. No URIBus or Grapholog integration yet.

## Animation 0.6.12.dev0

The two-pane observer now renders directory trees, independent scrolling (Tab selects pane), and Enter folds/unfolds the first visible row. A cyan animated arrow in the footer cycles through observed migration candidates. Space freezes playback and arrow animation; left/right navigate recorded snapshots. This is observation, not verified execution lineage. Grapholog integration remains pending.

## Animation impact preview (GitEv 0.6.13.dev0)

`gitev-animation --source ./semcod/gitev --target ./semcod/uriops --plan-symbol 'gitev/animation.py::snapshot'`

Underlined `[ref? ...]` rows are static name-based call/import hints, not resolved dependencies. Planned symbols are marked separately from observed moves. Replay preserves hints in each recorded frame. No code is modified. Dynamic calls, aliases and other repositories are not resolved. Grapholog integration remains pending.

## Grapholog export bridge (0.6.14.dev0)

Use Grapholog workspace export JSON outside scanned repositories. Pass the export
with `gitev-animation --grapholog-export graph.json --grapholog-project org/a
--grapholog-project org/b --source /path/a --target /path/b --plan-symbol a.py::parse`.
Project labels must match the export exactly. Graph hints are historical static
candidates, not live verification. No automatic execution or aliasing. Grapholog
must be installed separately; integration tested using a synthetic export fixture.

## Continuous Graph Refresh (0.6.15.dev0)

Install Grapholog separately. `make ci-graph` refreshes registry and graph before
and after tests, including failed tests. `make graph-refresh` refreshes on demand.
Set GRAPH_OUT to a dedicated directory outside the workspace. The atomic
`graph-state.json` points to a content-addressed graph export only when ready.
Pass that export to `gitev-animation --grapholog-export` with explicit org/repo
labels. The animation does not automatically follow the pointer yet.
The paired projection is advisory: inventory checks are not immutable snapshots,
and Grapholog's CLI was tested with an injected runner, not a native installation.

## Live graph switching (GitEv 0.6.16.dev0)

Run `gitev-graph-refresh --root ~/github --out ~/gitev-runtime` in a separate terminal after changes or via CI. Start the observer with:

```sh
gitev-animation --source ~/github/semcod/gitev --target ~/github/semcod/uriops --graph-state ~/gitev-runtime/graph-state.json --grapholog-project semcod/gitev --grapholog-project semcod/uriops --plan-symbol 'gitev/animation.py::snapshot' --record /tmp/gitev-graph-session.jsonl
```

The observer polls the publication, checks graph bytes, snapshot identity and registry digest, and records a frame even if only the graph changes. Failed or refreshing publications remove graph hints. Published does not mean the live workspace is unchanged. No execution authority is granted. Requires local URIops for digest verification. Native Grapholog and interactive curses were not tested in this release.

## 0.6.17.dev0: receipt-aware animation
Use `gitev.operations.observed_migration_plan` with an `Events(path, trace)` sink and the existing URIBus runtime. Start `gitev-animation --source SOURCE --target TARGET --events PATH --trace TRACE --record RECORD`. Receipt references are observational only, not proof of migration or authorization. The JSONL projection trusts the local event producer and does not independently verify URTLog custody. Native bus integration and terminal rendering remain untested; unit tests mock the planning boundary. Keep event and recording files outside scanned repositories.

## 0.6.18.dev0: local decision timeline

`gitev-timeline --events /tmp/gitev-live.jsonl --trace migration-001 --follow`
shows the existing local event projection in append order, with relative timestamps
and PLAN/LOG references. `--json` exports the bounded history. No native URTLog
chain verification or frame seeking is implemented. All records remain unverified.

## Unified console 0.6.19.dev0

`gitev-console --events /tmp/gitev-live.jsonl --trace migration-001 --source /path/to/source --target /path/to/target`

F1 dashboard, F2 migration, F9 timeline (or 1/2/9). Space pauses ingestion and snapshots; resume catches up on events, but intermediate filesystem states may be missed. Migration arrows step through retained frames; Tab selects a tree, Enter folds, Up/Down scroll. The console retains 200 frames and 500 timeline events in memory. It is read-only and does not establish causal links between events and frames. Optional graph-state and two grapholog-project labels reuse the existing publication reader. Existing standalone commands remain available. No native URTLog or interactive terminal validation in this release.

## Organization Evolution (0.6.20.dev0)

F4 (or 4) in gitev-console displays the first valid registry publication as baseline and subsequent publications as current. Pass `--registry /path/to/registry/current.json` and optionally `--target-architecture target.json` (projects list). Counts are indexed symbols, including classes, not only functions. Added/removed projects and dependency edges are observations of published registries, not verified migrations. Baseline is session-local. Registry freshness relative to the filesystem is not verified. No execution authority is granted.

## 0.6.21.dev0 - Git Diff inspector
F5 opens a read-only HEAD-to-working-tree diff for tracked files, including staged and unstaged changes. Tab switches source/target, R reloads, arrows scroll. This view displays local code on screen only; it is not historical replay and excludes untracked files. Git is required. Output is capped at 2000 displayed lines; subprocess output is buffered. No external diff or textconv. No native TUI rendering test performed.

## DSL observer (v0.9 integration preview)
Compile a typed plan using wellmanifest/refactoring/compiler.py. Start the
console before any changes to establish its observation baseline:

```sh
gitev-console --source /path/to/project-a --target /path/to/parser \
 --events /tmp/gitev.jsonl --trace migration-001 \
 --dsl-plan wellmanifest/refactoring/examples/recipe-plan.json \
 --dsl-project semcod/project-a --dsl-project semcod/parser
```
F7 shows the planned operations and disk matches; F2 shows observed tree diffs.
OBSERVED_MATCH is a structural candidate, not execution or validation evidence.
The baseline is in memory; no mutation, policy execution or LLM calls occur.
Project IDs are supplied by the operator, not verified against Git remotes.

## Runtime fixture preview (0.10)

`gitev-runtime-demo --out /tmp/new-fixture --events /tmp/fixture-events.jsonl` requires installed native URIBus. Output directory must not exist. This experiment creates its own fixed Python fixture, moves one function, checks 21 integer inputs, and restores the fixture on receipt failure. It does not execute arbitrary DSL plans or user code, and does not provide Docker isolation or publication authority. Tests use an injected fake bus; native integration remains unverified.

## v0.11 sensor observation

Use `gitev-sensor-live --before BASELINE --after CANDIDATE --image IMAGE@sha256:DIGEST --events /tmp/events.jsonl --out /tmp/new-diagnostics` on trusted snapshots. The image must already exist locally. The command emits sensor summaries to the existing TUI, saves private diagnostic logs, and returns nonzero on missing evidence, baseline failure or regression. It does not invoke models or authorize changes. Docker is not a complete security boundary for hostile code. Native Docker validation is pending.

## v0.12 sensor decision bridge (advisory preview)

`gitev.decision_bridge.propose(diagnostics, registry_path=..., root=..., advisor=..., context=..., events=..., strategies=['deterministic'], budget_available=True)` connects the existing sensor comparison and typed advisor. Supply diagnostics from `sensor_live.observe`, an existing URIOps current.json, and a configured trusted URTLog advisor. The bridge checks registry integrity and workspace inventory before and after inference. Strategies and budget are operator declarations, not qualified registry bindings. Sensor results are not authenticated or bound to immutable snapshots. No repair is executed. No native URIBus, Docker or Ollama integration test was run in this iteration. Raw sensor logs are not sent to the model. The API does not automatically invoke the bridge from the sensor CLI.

## v0.13: direct local Ollama advisory runtime

`gitev-ollama-decide --diagnostics /tmp/diagnostics.json --registry /tmp/registry/current.json --root ~/github --events /tmp/events.jsonl --trace migration-001 --strategy deterministic --strategy qwen3:4b --budget 1`

Uses local HTTP structured output, checks registry before and after inference, and never fabricates URTLog receipts or probabilities. Strategies and budget are operator declarations, not authorization. Diagnostics must be collected separately with gitev-sensor-live. Use existing gitev-stream for explicit generation; no automatic patch application or escalation. Native Ollama service not tested here.

## v0.14 Unified assessment CLI

`gitev refactor --root ~/github --source ~/github/semcod/gitev --target ~/github/semcod/uriops --out /tmp/gitev-assessment --image "$APPROVED_DOCKER_IMAGE"`

Read-only assessment: refreshes the workspace registry, runs independent Docker probes on source and target, and writes report.json and events.jsonl. Distinct projects are not a baseline/candidate pair; no regression inference or model invocation is performed. Model flags are configuration metadata only. Use gitev-console with the same source/target, --events /tmp/gitev-assessment/events.jsonl --trace refactor-001 --registry /tmp/gitev-assessment/registry/current.json. No automatic mutation or publication. Docker probes require a locally available digest-pinned image. Tests use mocked probes.

## Four-state sandbox preview v0.15

`gitev-sandbox prepare --source PATH --target PATH --out NEW_DIR` copies working trees (including untracked files, excluding Git metadata and selected caches). Review inputs for secrets. Copies are not immutable or an OS security boundary. Do not edit baseline. Edit only candidate copies. `gitev-sandbox compare --out DIR --image IMAGE@sha256:DIGEST` runs existing Docker probes separately for each pair. No publication or LLM execution. Docker runner tests are mocked. Use a trusted local image and ensure UID 65534 can access mounted directories. No cross-project integration tests yet. The manifest checks file content, not permissions or empty directories.

## v0.16 automatic console preview

Prepare a session with `gitev-sandbox prepare`, then run:

```sh
gitev-console --source /tmp/session/candidate/source --target /tmp/session/candidate/target --events /tmp/session/events.jsonl --trace refactor-001 --sandbox /tmp/session --visualization auto
```

F10 opens the four-state view; manual navigation disables auto routing, A re-enables it for subsequent typed events. The view checks baseline content against the manifest and displays candidate additions/removals/changes. It is read-only. Only recognized event kinds route the UI; not all producers emit these kinds yet. No Docker or Ollama integration test was run.

## v0.17: restricted deterministic repair

`gitev-repair --out SESSION --side source --file client.py --old old.core --new new.core --image IMAGE@sha256:DIGEST`

Run only on a trusted, exclusively owned four-state session, with no concurrent writers. Explicit module mapping is required. The repair handles single-line absolute from-imports, checks baseline and candidate probes before mutation, and restores the changed file if post-repair probes fail. Passing probes is not semantic equivalence or publication authority. No automatic DSL dispatch, LLM or native bus integration is provided. Docker execution is not tested in this release.

## v0.18 typed patch preview
`gitev-patch --out SESSION --side source --file client.py --image IMAGE --model qwen3:4b` proposes a single bounded replacement. Add `--apply` to permit candidate-only mutation and probe-based retention. Use only trusted, exclusive sessions and review code for secrets before sending it to Ollama. Proposal output contains code. No publication authority, native policy evaluation or automatic escalation is implemented. Tests use mock inference and probes.

## v0.19 repair history preview
Use `gitev-patch --record-diff --apply` with the existing required arguments to record forward and reverse diffs. F6 in gitev-console displays the recorded diff lines. Auto mode follows repair diff events; later validation events may change the view. This is read-only history, not rollback control. Code fragments are sensitive; opt in only for approved files. No native Ollama or Docker qualification was performed.

## v0.20 bounded repair orchestration

`gitev-orchestrate --out SESSION --side source --file client.py --image IMAGE --registry REGISTRY --root WORKSPACE --old old.module --new new.module --budget 4 --apply`

Without --apply, diagnostics only. Budget counts D1 and Qwen calls, not probes. Each model is attempted at most once; D1 may choose either model. Only an operator-selected candidate file is eligible. Registry must already be current; no automatic registry refresh or native policy authorization is implemented. Use only a trusted, exclusively owned session and review code for secrets before enabling model calls. No publication. Tests use injected adapters; Docker and Ollama not exercised.

## v0.21 Multi-repository sandbox preview

`gitev-multi prepare --projects projects.json --out /tmp/multi-session` accepts a JSON mapping of org/repo IDs to existing local directories. `gitev-multi compare --out /tmp/multi-session --image "$APPROVED_DOCKER_IMAGE"` runs per-project probes. `gitev-multi rollback --out /tmp/multi-session` restores all candidate trees from baseline and retains the failed tree. Only use trusted, exclusive sessions; directory swaps are not crash-atomic. No cross-project integration tests, automatic migration or publication are implemented by this module. Original working trees are not modified. Review secrets before copying. Existing TUI can observe JSONL events and selected pairs of candidate directories.

## v0.22: Migration schedule preview

`gitev-schedule --plan plan.json --graph graph.json --manifest session/multi-manifest.json`
produces a deterministic advisory DAG schedule. Only disjoint observation steps
share a wave; other operations are serialized. Direct Grapholog incoming symbol
edges identify possible consumers and missing sandbox projects. Mutation waves
require registry refresh. No operation is dispatched; graph completeness and
execution authority are false. Snapshot freshness and typed contract validation
must be established separately. Blockers are diagnostic, not executable gates.

## v0.23 Cross-repository integration preview

Run `gitev-integration --out SESSION --image IMAGE@sha256:DIGEST --suite TRUSTED_TEST_DIR --roots roots.json`. Roots maps each org/repo to `.` or `src` (explicit relative import directory). The same independent unittest suite runs against baseline and candidate in separate read-only network-disabled Docker containers. Dependencies must already exist in the image. No package installation, publication or authorization. The report is advisory; Docker transport was tested with an injected runner only. Session must be trusted and exclusively accessed. Check import name collisions and test identities independently. Raw logs are not persisted.

## v0.24 Multi-repository observation

Use `gitev-console --multi-sandbox SESSION --source SESSION/candidate/org/a --target SESSION/candidate/org/b --events SESSION/events.jsonl --trace refactor-001` and F3. Left/right navigate recent observed changes; up/down scroll. Unique matching fingerprints across repositories are candidates only. The view tracks projects in the initial manifest, does not execute migrations, and retains up to 200 frames in memory. Polling may miss intermediate states. Pause stops observation, not execution. No native Docker/Ollama/URIBus or interactive terminal qualification in this release.

## v0.25 Operational learning preview
`gitev-learning --records attempts.jsonl --problem import --environment py311`
Ranks local sensor-report records using the existing experience.rank implementation.
Records are not authenticated URTLog receipts. No automatic replay or execution.
Use `gitev.learning.record` to construct a record from complete baseline/candidate
sensor maps. Only a healthy baseline is accepted. Keep reports outside source trees.

## v0.91
See semcod/gitev/SELF-REFACTOR.md and before-self.json / after-self.json.

## v0.95
Containerized side-effect comparison preview; see semcod/gitev/CONTAINER-EFFECTS.md.

## Runtime Preview 2
See [SESSION-ORCHESTRATOR.md](SESSION-ORCHESTRATOR.md).

## Preview 4
See [PREVIEW4.md](PREVIEW4.md) for automatic review-only planning.

## Preview 5
See [PREVIEW5.md](PREVIEW5.md) for cooperative session control.

## Preview 6
See PREVIEW6.md and scripts/qualify.py. Production remains blocked.

## RC1
See [RC1.md](RC1.md) for the fail-closed release review.

## RC1.1
See [RC1.1.md](RC1.1.md) for authenticated evidence preview.

## RC1.2
See [RC1.2.md](RC1.2.md) for optional local executor policy.

## RC1.3
See [RC1.3.md](RC1.3.md).

## RC2 preview
See [RC2.md](RC2.md) for durable evidence review.

## RC2.1
Mandatory local policy for recipe execution; see RC2.1.md. Production blocked.

## RC2.2
See [RC2.2.md](RC2.2.md).

## RC2.3
See [RC2.3.md](RC2.3.md) for the opt-in transaction API.

## RC2.4
See [RC2.4.md](RC2.4.md).

## RC2.5
See [RC2.5.md](RC2.5.md) for mandatory grant configuration.

## RC3 qualification preview
See [RC3.md](RC3.md). Production remains blocked.

See RC3-FINAL.md for regression closure.

## RC3.1
See [RC3.1.md](RC3.1.md) for operator grant issuance.

## RC3.2
See [RC3.2.md](RC3.2.md) for the disposable deployment demo.

RC3.3: see [RC3.3.md](RC3.3.md) for native Podman preflight.

## RC3.4
See [RC3.4.md](RC3.4.md) for local Ollama smoke qualification.

RC3.5: see [RC3.5.md](RC3.5.md) for URTLog delivery integration and remaining blockers.

RC3.6: see [RC3.6.md](RC3.6.md) for combined demonstration preflight.

## RC4
See [RC4.md](RC4.md), [RC4.1.md](RC4.1.md), [RC4.2.md](RC4.2.md), and [RC4.3.md](RC4.3.md) for installation audit, native qualification collector, and security hardening.

## RC5
See [RC5.md](RC5.md), [RC5.1.md](RC5.1.md) (OS identity provisioning preview), [RC5.2.md](RC5.2.md) (Authorization Broker), [RC5.3.md](RC5.3.md) (Central authority preview), [RC5.4.md](RC5.4.md) (Sandbox Snapshot Integrity), [RC5.5.md](RC5.5.md) (Model Authorization), [RC5.6.md](RC5.6.md) (Authenticated Release Evidence), and [RC5.7.md](RC5.7.md) (Python supply chain inventory). Production remains blocked.

## RC6
See [RC6.md](RC6.md) for the production qualification collector. Production remains blocked.
