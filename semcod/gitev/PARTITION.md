# Architecture partitioning preview

`gitev-partition --graph graph.json --history benchmark.json --threshold 0.5`

Inputs: Grapholog graph.v1 export and gitev-benchmark JSON. Exact project/path/qualified-name matching is required. Structural symbol edges and Jaccard similarity of commit sets define connected components within a repository. At least one member must be a historical review candidate. Ranking uses observed internal edge retention, then summed symbol changes (not unique commits). No execution or qualification is authorized. Graph freshness, missing edges, dynamic calls, independent lifecycle and extraction cost remain unverified. Connected components can chain weakly related endpoints. This is not a calibrated prediction of extraction success.
