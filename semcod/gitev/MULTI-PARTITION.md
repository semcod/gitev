# Multi-algorithm graph partitioning (workspace v0.48)

Install `pip install -e '.[graph]'`. Run `gitev-multi-partition --graph examples/partition-graph.json --history examples/partition-history.json --threshold 0.5`.

All four algorithms use the same intra-project edges filtered by historical Jaccard similarity. Louvain uses seed 0. Groups without a historical review candidate and singleton groups are excluded. Boundary metrics use the original directed call/import graph, not the filtered graph. Pareto maximizes coverage and retention; empty groups cannot win. Results are advisory only. Graph freshness, behavioral equivalence and authorization remain unverified. NetworkX is optional; no model is called. No native Grapholog or production organization benchmark was performed.
