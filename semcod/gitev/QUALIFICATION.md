# Recipe qualification preview

`gitev-recipe-qualify --projects projects.json --out /tmp/qualification --examples examples.json --cases cases.json`

Projects maps org/repo to trusted clean Git repositories. Examples use the existing recipe-learning format. Cases is an array of objects with project, file (relative Python path), expected_sha256 (independently computed expected UTF-8 output), and negative (boolean; true requires zero rewrites). Supply both positive and negative cases. Exactly one mined replay candidate is supported. Worktrees are retained for inspection; use git worktree remove after reviewing them. Failed cases do not write their proposed output, but earlier successful changes remain in the experimental candidate. No production authorization, policy evaluation or dynamic tests are implied. Use trusted inputs and exclusive access to the session.
