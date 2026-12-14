# Side-effect qualification (preview)

Run `gitev-side-effects --left package.a:fn --right package.b:fn --cases cases.json --trusted-local`.
Cases follow behavioral_similarity's JSON format. Each side runs in a fresh Python process and temporary working directory. The report compares return/exception and argument mutation fingerprints, final working-directory tree, environment changes and Python stdout/stderr. Timing is informational. Missing or failed observations are unknown, never matches.

Trusted code only: subprocesses are not security sandboxes. Network, child processes, external paths, transient writes, native stdout, global state and memory are not monitored. Timeout applies to the direct subprocess, not its descendants. No authorization is granted. Do not use secrets in fixtures. Docker/Podman and Policy DSL integration remain pending.
