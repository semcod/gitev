# Git worktree variants (preview)

Use trusted local repositories with clean working trees. Only committed HEAD content is included. Worktrees share Git metadata and object storage; they are not security sandboxes. Checkout filters may execute locally. Do not use for untrusted repositories. No publication or automatic deletion is performed.

`gitev-worktrees prepare --projects projects.json --out /tmp/session --variant baseline --variant candidate --variant alternative`

`gitev-worktrees inspect --out /tmp/session`

The manifest pins each original HEAD. Inspect reports current HEAD and porcelain status per variant. To clean up, review changes and use `git -C ORIGINAL worktree remove PATH` for each worktree; do not force removal of dirty worktrees. Existing copy-based sandbox remains separate. Git metadata is modified by worktree registration, but original checked-out files are not changed. Use exclusive access during preparation. Failed setup cleanup is best effort.
