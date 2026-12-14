# URIOps 0.1.0
Prototype: immutable Git blob planning, URI operation registry, no execution authority. code2llm and nlp2cmd entries are capability probes only, not functional adapters. Adopt published new-project governance via Goal before implementation in governed repositories. Future execution must use canonical worktrees and independent validation. No automatic publishing.

## URI API preview (0.2.0)
`uriops-api uriops://registry/list` exposes the read-only registry.
`uriops-api uriops://git/plan --params '{"source":"repo-a","target":"repo-b","paths":["src/a.py"]}' --dry-run` creates an advisory receipt.
This is a local subset inspired by wellmanifest/nl-uri-dsl-llm and nl-api-llm, not a certified implementation. No execution, MCP, REST, Taskand, external adapters or LLM fallback yet. Legacy CLI remains available. Receipts are local, not the canonical fleet receipt schema.
