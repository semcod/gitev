# Recipe promotion preview

`gitev-recipe-promote --export events.json --problem import --environment py311 --recipe-sha SHA --project org/repo --root /path/to/repo --source core.py --expected-sha SHA --out /tmp/new-session --trusted-local`

Requalifies exported events, selects an eligible import rewrite, checks tracked source bytes, prepares detached worktrees and applies the rewrite only to the candidate. AST syntax is checked. No dynamic evidence, registry promotion, policy authorization or publication is implied. Worktrees are retained for review, including on failure after preparation. Use trusted repositories only. Remove worktrees using git worktree remove after review.
