# Self benchmark v0.80

Run from semcod/gitev: `PYTHONPATH=.:../uriops python -m gitev.self_benchmark --root ../..`.
The report is a read-only audit of the extracted workspace, not a Git history benchmark. It scans top-level Python package files in GitEv and URIOps for exact top-level function AST duplicates, including names. It reuses self_audit for module statistics. No migration or authorization is performed.

Four digest groups were found. Keep their distinct serialization contracts: strict JSON (allow_nan=False), default separators with ensure_ascii=True, raw bytes, and compact JSON with default NaN handling. Before consolidation, verify dependencies, public contracts, and golden hash vectors. Prefer existing providers only after qualification.

The report includes the new benchmark module itself. Git history is unavailable in the extracted archive. Grapholog, registry lookup, Docker and LLM were not executed. The benchmark is structural, not proof of behavioral equivalence.
