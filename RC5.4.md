# RC5.4 Preview — snapshot consistency

Recheck authenticated inputs immediately after multi_repo.prepare and compare original, baseline and candidate inventories before execution. Existing rollback retained. Tests cover independent copies and injected copy drift. This is not an immutable or atomic filesystem snapshot: same-UID writers, excluded files, metadata and TOCTOU remain outside guarantees. Btrfs and OS-enforced read-only baseline remain TODO. No native infrastructure or full regression performed.
