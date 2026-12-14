# Worker placement v0.60

Advisory scheduling only. Input workers are JSON objects with id, epoch,
observed_at (Unix seconds), slots, busy, ram_mb (available), operations (URI list),
and repositories (project-to-commit mapping). Only history analysis is supported.
Each assignment reserves one slot and an estimated 512 MiB in the planning model.
No network dispatch or real resource reservation occurs. Worker claims are unverified.

    gitev-worker-schedule --jobs jobs.json --workers workers.json --epoch REV --now $(date +%s)

Missing capacity, stale observations or mismatched revisions leave jobs pending.
