"""Read-only Git HEAD versus working tree diff, bounded and opt-in."""
import subprocess

LIMIT = 2000

def read_diff(root, path=None):
    # No external diff drivers, textconv or shell. Includes staged and unstaged changes.
    # A four-state snapshot may be inside the controller checkout. Explicit
    # .git accepts linked worktree files and stops Git walking up to a parent.
    args = [
        "git", "--no-pager", "-C", str(root), "--git-dir=.git", "--work-tree=.",
        "--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv",
        "--no-color", "HEAD", "--",
    ]
    if path is not None:
        args.append(path)
    try:
        result = subprocess.run(args, capture_output=True, timeout=8, check=True)
    except (OSError, subprocess.SubprocessError):
        return ['[unavailable] Git diff failed or HEAD missing']
    lines = result.stdout.decode('utf-8',errors='replace').splitlines()
    return (lines[:LIMIT] + ['[truncated]']) if len(lines)>LIMIT else (lines or ['[no tracked changes]'])

def color(line):
    if line.startswith(('+++','---','diff ','index ')): return 4
    if line.startswith('+'): return 1
    if line.startswith('-'): return 2
    if line.startswith('@@'): return 3
    return 0
