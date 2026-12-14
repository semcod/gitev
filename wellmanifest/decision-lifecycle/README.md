# Decision Lifecycle — candidate 0.1.0

Status: draft; not adopted or published.

## Purpose
Own the situation context, decision evidence, outcome linkage and replay requirements. Adopt rather than duplicate scope, registry, policy-dsl, nl-uri-dsl-llm, autonomy, authority-lifecycle, taskand, logs and validation-attestation.

## Normative proposal
1. Observe and preserve baseline before proposing changes.
2. Bind decisions to scope, process, state, registry and evidence digests.
3. Prefer deterministic operations and qualified experience.
4. Filter candidates by scope, contract, availability and policy; allow abstention.
5. Use typed decisions; model output never grants authority.
6. Validate policy and authority independently before execution.
7. Isolate execution and compare outcomes against baseline.
8. Record PLAN/LOG references and independent validation evidence.
9. Replay historical cases before promoting new recipes or generator rules.
10. Never expand authority through learning.

## Adoption
Use the official new-project adopter at a verified immutable revision. No governance files are fabricated here.

## Candidate registry freshness requirement
Every CI run MUST verify discovery freshness before decisions and after structural changes. Removed capabilities MUST be excluded from new menus. Decisions MUST bind the exact registry revision and be revalidated before execution. Discovery never grants authority. Failed refresh MUST block the dependent CI stage. These are draft requirements, not published conformance claims.

### Candidate epoch rule
A decision must bind its registry revision and workspace evidence. A changed
workspace or registry invalidates the decision until re-evaluated. Production
execution must additionally bind an immutable candidate or protected lease;
checking a digest alone cannot prevent concurrent mutation.

### Candidate incremental refresh requirement
A CI run must verify the workspace inventory before and after discovery. Reuse of discovery results requires matching project fingerprints and generator revision. Removed projects must not contribute candidates to the new epoch. Cache integrity is not authorization. Semantic migration lineage requires independent evidence.

### Candidate lineage requirement
Cross-repository symbol matches MUST remain hypotheses until independently verified against contracts, provenance and behavior. Duplicate matches MUST NOT create automatic URI aliases. A changed registry epoch invalidates prior decisions. Discovery errors MUST NOT be interpreted as evidence of removal.

### Candidate capability identity (draft)
Discovery identities MUST NOT transfer authority. A relocation fingerprint is
only a hypothesis; stable logical identity across implementations requires
independent contract and runtime evidence. Historical predecessor references
must remain distinct from executable aliases. Registry revisions bind the
identity projection used by a decision.

### Candidate dependency-impact requirement
CI MUST consider both previous and current dependency graphs when a provider moves or disappears. Unknown or dynamic dependencies MUST NOT be interpreted as proof of no impact. Selective tests are advisory until independently qualified; full validation remains required.

### Draft: import evidence
Impact analysis should preserve source location and distinguish declared dependencies from observed static imports. Ambiguous providers and incomplete analysis must not authorize skipping validation. Runtime evidence and independent qualification remain necessary.

### Structural relocation evidence (draft)
Name-independent body fingerprints and matching signatures are advisory evidence only. Duplicate bodies, surviving source locations and changed signatures block this matching route. No alias, authority or semantic equivalence follows from a structural match. CI refreshes the evidence before and after tests.

### Observability profile (draft)
Display observed current architecture separately from declared target. Associate CI events with a trace and registry revision. Never represent unexecuted model calls or unevaluated policy as successful. The observer grants no execution authority.

### Draft observability clarification
Model response, local validation, native policy evaluation and execution authority
MUST be distinguishable. Missing evaluation MUST NOT be rendered as PASS.
Presentation projections SHOULD exclude secrets and arbitrary model output.

### Draft streaming observability requirement
Model request, partial response, completion, failure, validation and authorization are distinct events. Partial output MUST NOT be executed. Content previews require explicit disclosure configuration; metrics-only is the default. Transport completion does not establish semantic validity.

### Draft visualization profile
Observed snapshot changes MUST be distinguished from planned and independently verified moves. Animation frames MUST NOT confer execution authority. Presentation MAY interpolate a visual arrow but MUST NOT represent interpolation as an observed execution event.

Draft observability requirement: distinguish planned symbols, observed changes, and static reference hints from verified dependencies. A name match must not authorize a migration or justify skipping tests.

### Graph freshness (draft)
Bind architecture evidence to registry revision and graph snapshot ID. A failed
refresh must not present historical evidence as current. Interpolated animation
frames do not constitute execution evidence or authority.

### Live graph projection (draft)
Observers should distinguish published graph evidence from verified live workspace freshness. A failed, incomplete or inconsistent publication must not retain active graph hints. Replay preserves the projection associated with each observed frame; animation is not execution evidence.

Draft observability requirement: distinguish receipt references, observed filesystem changes and independently verified migration outcomes. A planning receipt must never be rendered as a completed transfer.

### Timeline observability (draft)
Local presentation events MUST NOT be represented as independently verified custody
records. Preserve append order and correlation references; timestamps alone do not
establish causality. A verified replay requires the original evidence and contracts.

### Unified observation (draft)
Views SHOULD share a session and retain evidence provenance across navigation. A presentation pause MUST NOT be interpreted as a runtime stop; historical navigation MUST NOT mutate source code. Temporal proximity alone MUST NOT be interpreted as causal linkage.

Draft observability requirement: organization topology views distinguish baseline, current published inventory and declared target. Missing projects and changed dependency edges are not proof of a repository split. Display registry revision and freshness limitations.
