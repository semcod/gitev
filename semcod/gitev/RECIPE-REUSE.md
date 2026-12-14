# Recipe reuse preview (workspace 0.45)

Read-only advisory matching using the generated recipe registry, a caller-pinned revision, a selected Python file, a sensor diff and an explicit old/new module mapping. No model calls or writes to candidate code. Static evidence is not authenticated. The caller must independently verify the regression, scope and dependency closure; matching a module does not prove that every imported symbol moved.

```
python -m gitev.recipe_reuse --registry registry.json --revision "$REVISION" --file client.py --diagnostics diagnostics.json --old-module old.core --new-module new.core
```

The registry is the `registry` field of the registry-evolution output. Diagnostics must contain `diff.changes` with before/after/classification. Output includes source and expected SHA-256, recipe URN and advisory status. No automatic dispatch or policy bypass. Next: authenticated evidence and integration with orchestrator.
