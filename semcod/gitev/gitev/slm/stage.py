"""Overlay a verified preview on a full copy of the project so its checks can run.

``preview`` keeps only changed files, selected tests and explicit support. Real packages
import their other modules, so the operator previously copied the tree by hand. ``stage``
copies the tracked files of ``root`` (``git ls-files``; a plain walk outside Git), then
replaces every changed file with the preview candidate. It refuses source drift since the
plan, a preview for another pin, or a baseline that no longer matches the planned input.
Nothing is executed and the source tree is never written.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from .plan import read
from .preview import _verified_inputs

MAX_FILES = 20000
MAX_BYTES = 512 * 1024 * 1024
# Build and tool artefacts only: dot-files such as .github/ or .dockerignore are project files.
SKIP = {".git", ".worktrees", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache",
        ".mypy_cache", ".ruff_cache", ".tox", ".nox"}


def _tracked(root, exclude=()):
    top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached"],
                            capture_output=True)
    # Only the checkout root itself: a directory nested in another repository is walked.
    if top.returncode == 0 and Path(top.stdout.strip()).resolve() == root and listed.returncode == 0:
        names = [n for n in listed.stdout.decode("utf-8").split("\0") if n]
        return "git", names
    names = []
    exclude = {Path(e).resolve() for e in exclude}
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and (Path(folder) / d).resolve() not in exclude)
        rel = Path(folder).relative_to(root)
        names.extend((rel / f).as_posix() for f in sorted(files) if not f.endswith((".pyc", ".pyo")))
    return "walk", names


def stage(root, bundle, pin, preview_dir, out):
    root = Path(root).resolve(strict=True)
    _, source, _ = _verified_inputs(root, bundle, pin, None)
    checks = json.loads(read(preview_dir, "checks.json"))
    if checks.get("pin") != pin:
        raise ValueError("preview belongs to another plan")
    changed = checks.get("changed", [])
    candidates = {}
    for name in changed:
        if name not in source or read(preview_dir, f"baseline/{name}") != source[name]:
            raise ValueError(f"{name}: preview baseline does not match the planned input")
        data = read(preview_dir, f"candidate/{name}")
        compile(data, name, "exec")
        candidates[name] = data
    result = {"schema": "gitev.slm.stage/v1", "pin": pin, "changed": changed,
              "focused_argv": checks.get("focused_argv"), "publication_authorized": False}
    if "dependency_matrix" in checks:
        result["dependency_matrix"] = checks["dependency_matrix"]
    return _overlay(root, candidates, out, result, (bundle, preview_dir))


def stage_extraction(root, extraction, out):
    """Overlay a deterministic extraction after checking its baseline against the source."""
    root = Path(root).resolve(strict=True)
    receipt = json.loads(read(extraction, "extract.json"))
    if receipt.get("schema") != "gitev.slm.extract/v1":
        raise ValueError("not an extraction receipt")
    candidates = {}
    for name, digest in receipt["inputs"].items():
        current = read(root, name)
        if hashlib.sha256(current).hexdigest() != digest or read(extraction, f"baseline/{name}") != current:
            raise ValueError(f"{name}: source changed since the extraction")
        data = read(extraction, f"candidate/{name}")
        compile(data, name, "exec")
        candidates[name] = data
    result = {"schema": "gitev.slm.stage/v1", "extraction": sorted(h["name"] for h in receipt["helpers"]),
              "changed": sorted(candidates), "publication_authorized": False}
    return _overlay(root, candidates, out, result, (extraction,))


def _overlay(root, candidates, out, result, exclude):
    # GitEv's own bundle, preview or extraction directories never become project files.
    kind, names = _tracked(root, exclude)
    if len(names) > MAX_FILES:
        raise ValueError("too many files to stage")
    missing = sorted(set(candidates) - set(names))
    if missing:
        raise ValueError("changed files are not tracked: " + ", ".join(missing))
    out = Path(out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    total = copied = 0
    for name in names:
        src = root / name
        if src.is_symlink() or not src.is_file():
            continue
        data = candidates.get(name)
        if data is None:
            data = src.read_bytes()
        total += len(data)
        if total > MAX_BYTES:
            raise ValueError("project too large to stage")
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        os.chmod(dest, 0o700 if os.access(src, os.X_OK) else 0o600)
        copied += 1
    result = {**result, "source": kind, "files": copied}
    (out / ".gitev-stage.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    return result
