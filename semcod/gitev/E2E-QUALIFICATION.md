# End-to-end fixture qualification

Run from semcod/gitev: `PYTHONPATH=.:../uriops pytest -q tests/test_recipe_e2e.py`.
The two scenarios use three real Git repositories, the actual DSL compiler,
registry generator, executor and repair adapter. The injected runner executes
only the trusted fixture using local Python, not Docker. No LLM is used.

Important: registry epochs include Git identity. A registry built on original
Git repositories differs from one built on disposable copies without .git.
Prepare a preview copy using multi_repo.prepare, generate the registry against
its candidate directory, and compile the plan against that revision. Do not
silently substitute the original registry epoch. A future bridge should bind
both epochs and verify original commit identities explicitly.

Global rollback now refreshes the registry against the restored candidate.
No publication authority is granted. Native Docker, model inference, URTLog
and policy qualification remain unverified.
