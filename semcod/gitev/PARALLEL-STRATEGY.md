# Parallel strategy preview (workspace 0.41)

Run only on trusted, clean repositories. Supply an independently prepared expected Python file. Worktrees share Git metadata; they are not security sandboxes. Do not edit the session concurrently. The command never publishes or executes generated code. Failed candidates remain for inspection.

```
gitev-parallel-strategy --projects projects.json --out /tmp/experiment --project semcod/demo --file client.py --old old.core --new new.core --expected expected.py --workers 4 --model-workers 1
```

Add `--ollama` to request local inference; inspect source for secrets first. Offline model variants are unavailable, not failed. Validation is exact bytes and compilation only, not behavioral qualification. The report includes worktree status and per-strategy wall time (including model queue time), calls and tokens. No automatic winner or publication.
