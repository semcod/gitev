# Architecture convergence (preview)
Compare three Grapholog graph.v1 exports. Supply per-state aliases mapping relocated qualified symbol identities to stable identities. Aliases are operator assertions, not verified equivalence. Measures repository-level cross edges, SCC cycles, symbol placement mismatches and typed edge symmetric difference. Improvement requires no increase in either distance and a decrease in at least one. No execution or publication authority. Graph freshness and behavioral equivalence remain unverified. Only symbol-to-symbol calls/imports are counted; empty edge ratios are null.

Example from this directory:

```sh
python -m gitev.convergence --baseline examples/partition-graph.json --candidate examples/convergence-candidate.json --expected examples/convergence-candidate.json --aliases examples/convergence-aliases.json
```
