# GitEv TODO

- [x] Adopt `wellmanifest/new-project` (`v0.20.176`) governance and `wellman` baseline standards (`ticket-001`).
- [x] Map workspace paths in `.governance/manifest.json`, ignore `.hypothesis/`, and add `errors/README.md` (`ticket-002`).
- [x] Deliver RC2.4–RC3-FINAL workspace update across `ticket-003` (`semcod/gitev/**`), `ticket-004` (`wellmanifest/refactoring/**` + `RC*.md`), and `ticket-005` (`README.md`, `TODO.md`).
- [x] Allow `scripts/*.py` in `application` workstream (`ticket-006`).
- [x] Deliver audited & fixed RC3.2/RC3.3 across `ticket-007` (`scripts/demo.py`, `scripts/podman_qualify.py`, `scripts/test_demo.py`, `scripts/test_podman_qualify.py`, `Makefile`, `RC3.2.md`, `RC3.3.md`) and `ticket-008` (`README.md`, `TODO.md`).
- [x] Add `Makefile` `check:` target and run package test suites via `pytest` (`ticket-009`).
- [x] Replace `networkx` SCC in `gitev/convergence.py` with stdlib Tarjan for offline OneDev parity (`ticket-010`, PR #10).
- [x] Complete `wellman/docs` conformance and align root `VERSION` (`0.7.16.dev0`) across `ticket-011` (`VERSION`, `docs/README.md`, PR #11) and `ticket-012` (`.governance/docs.json`).
- [ ] Complete native Docker / Podman container integration qualification.
- [ ] Complete native Ollama (`d1:3b` / `qwen3:4b`) advisory runtime qualification.
- [ ] Integrate native Wellmanifest Policy DSL, URTLog, and URIBus enforcement.
