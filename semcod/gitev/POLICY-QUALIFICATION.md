# Policy qualification v0.44

Read-only bridge to the existing Wellmanifest refactoring policy evaluator.
Use `gitev-policy-qualify --help`. Supply trusted local bridge and upstream checker paths and independently approved SHA-256 digests for checker and policy. The bridge itself must be trusted Python code. Current dynamic reports cannot establish authenticated behavioral, contract or registry epoch evidence; therefore this release always blocks promotion. Exit code 1 means blocked. No native parser test is claimed; the adapter test uses a fixture bridge.
