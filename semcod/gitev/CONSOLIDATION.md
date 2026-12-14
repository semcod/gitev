# Consolidation preview

Run `gitev-semantic-duplicates --root ~/github --org semcod > similarity.json`.
Choose an exact occurrence from a candidate group as `canonical`. The spec JSON contains `fingerprint` (group sha256), `canonical` (complete occurrence object), `revision` (64 hex registry revision), and `baselines` (project to urn:sha256 reference). Run `gitev-consolidate --root ~/github --report similarity.json --spec spec.json`.

The proposal rechecks pinned HEAD and structural fingerprints. Its evidence_dsl is a typed observation/test plan, not a consolidation mutation. The existing remove_duplication contract is undefined. Registry and baseline references are syntactically checked only. Canonical choice is explicit; package licensing, dependency closure, behavior and policy must be verified before mutation. No source changes are made.
