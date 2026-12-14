# Experience qualification (v0.87)

Run `gitev-experience-qualify --export events.json --problem import --environment py311`.
JSONL exports are also supported. Input must use the explicit decision, patch and sensor references accepted by `urt_learning.correlate`. Ordinary terminal observation receipts are not sufficient.

The adapter reuses correlation and recipe replay. Conflicting attempt payloads, conflicting event IDs or rejected correlation records block advisory promotion. A replay candidate requires two distinct training inputs and an independent holdout with successful replay. The next gate is fresh worktree qualification using `recipe_qualification`; it is not invoked automatically. Hashes establish consistency, not authenticity. No execution or publication authority is granted.
