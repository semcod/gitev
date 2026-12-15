# RC3 qualification preview

Runtime code unchanged from RC2.5. Migrated four test files to the current authentication interface; unit tests use trusted callbacks or mocked executor, not real grants.

Results: GitEv excluding Recipe E2E: 302 passed, 2 skipped, 8 subtests passed. Recipe E2E: 2 failed (authenticated transaction required; legacy implicit repair fixtures). URIOps: 31 passed, 1 skipped. Refactoring: 45 passed. Total 378 passed, 2 failed, 3 skipped.

Production BLOCKED. Docker, Podman, Ollama and nvidia-smi not found on PATH. Native integration not verified. Next: migrate E2E to explicit authorized repair and real execute_granted; operator grant CLI; native qualification. No remote changes.
