"""Private, one-shot adapter executed with the operator's Projan Python -IB.

Do not import GitEv, a project package or the Projan CLI here. The selected
inventory is read twice. Analysis runs on a private copy of the first read.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

MAX_FILES = 4096
MAX_BYTES = 64_000_000
MAX_FILE = 4_000_000
CONFIGS = ("pyproject.toml", "redup.toml", "prefact.yaml", ".gitignore", ".ruff.toml", "ruff.toml")


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _library_hash(package):
    # Local editable packages may change with no release/version bump.
    spec = find_spec(package)
    if not spec or not spec.origin:
        raise ImportError(package)
    root = Path(spec.origin).parent
    files = sorted(p for p in root.rglob("*") if p.suffix in (".py", ".so", ".pyd"))
    if not files or len(files) > MAX_FILES or sum(p.stat().st_size for p in files) > MAX_BYTES:
        raise ValueError("unsupported analyzer installation")
    manifest = [(p.relative_to(root).as_posix(), _hash(p.read_bytes())) for p in files]
    return _hash(json.dumps(manifest).encode())


def _tools(pa):
    versions = {name: version(name) for name in ("projan", "code2llm", "redup", "prefact")}
    versions["python"] = sys.version.split()[0]
    versions["library_sha256"] = {p: _library_hash(p) for p in ("code2llm", "redup", "prefact")}
    for name in ("project_analysis", "analysis_compat", "graph_compat", "tsx_compat"):
        versions[name] = _hash(Path(pa.__file__).with_name(name + ".py").read_bytes())
    ruff = shutil.which("ruff")
    versions["ruff"] = _hash(Path(ruff).read_bytes()) if ruff else None
    for module in ("_providers", "refresh_state"):
        versions[module] = _hash(Path(__file__).with_name(module + ".py").read_bytes())
    return versions


def _project_files(root, pa):
    from code2llm.core.analyzer import ProjectAnalyzer

    ignore = root / ".gitignore"
    if ignore.is_symlink() or (ignore.exists() and (not ignore.is_file() or ignore.stat().st_size > MAX_FILE)):
        raise ValueError("invalid gitignore")
    analyzer = ProjectAnalyzer(pa.build_config(), root)
    # code2llm 0.5.183 also applies exclude patterns to absolute paths.
    # An ancestor .worktrees/ or .subactor/ would exclude the entire project.
    # Keep gitignore and pruning, but evaluate exclusions from this root.
    filters = analyzer.file_filter
    accepts = filters._passes_excludes

    def relative_excludes(full, basename, relative):
        if relative is None:
            raise ValueError("outside project")
        return accepts(f"/{relative}", basename, relative)

    with patch.object(filters, "_passes_excludes", relative_excludes):
        return analyzer._collect_files(root)


def _source_bytes(path, remaining):
    if not path.is_file() or path.resolve(strict=True) != path or path.stat().st_nlink != 1:
        raise ValueError("expected unlinked regular files")
    limit = min(MAX_FILE, remaining)
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("project exceeds input limits")
    return data


def _inventory(root, pa):
    selected = {}
    for filename, module in _project_files(root, pa):
        name = Path(filename).relative_to(root).as_posix()
        if name in selected or Path(name).name == ".env" or Path(name).name.startswith(".env."):
            raise ValueError("unexpected source inventory")
        selected[name] = module
    if not selected:
        raise ValueError("empty Projan inventory")
    names = set(selected) | {k for k in CONFIGS if (root / k).exists() or (root / k).is_symlink()}
    if len(names) > MAX_FILES:
        raise ValueError("too many files")
    sources = {}
    remaining = MAX_BYTES
    for name in sorted(names):
        sources[name] = _source_bytes(root / name, remaining)
        remaining -= len(sources[name])
    return selected, sources


def _duplicates(root, selected):
    from redup.core.config import config_to_scan_config, load_config
    from redup.core.pipeline import analyze

    config = config_to_scan_config(load_config(root), root)
    # No embedding downloads. Use the same frozen source set as Projan.
    config.semantic_enabled = False
    config.exclude_patterns = []
    config.include_tests = True
    config.target_files = sorted(p for p in selected if Path(p).suffix in config.extensions)
    if not config.target_files:
        return 0, []
    result = analyze(config)
    if result.stats.files_scanned != len(config.target_files):
        raise ValueError("incomplete duplicate scan")
    groups = []
    for group in result.groups:
        members = sorted((f.file, f.line_start, f.line_end, f.function_name or "") for f in group.fragments)
        if any(f not in selected for f, *_ in members):
            raise ValueError("unexpected duplicate path")
        groups.append({"group": group.id, "kind": group.duplicate_type.value, "members": members,
                       "actionability": group.metadata.get("actionability", "review")})
    return result.stats.files_scanned, sorted(groups, key=lambda g: g["group"])


def _scan_sources(scanner, sources):
    # Prefact 0.1.69 treats a failed Ruff batch as an empty result, even on
    # invalid configuration. Keep failures visible in this one-shot process.
    run = subprocess.run
    failed = []

    def observe(cmd, *args, **kwargs):
        if not isinstance(cmd, list) or cmd[:2] != ["ruff", "check"] or "--no-fix" not in cmd:
            failed.append(True)
            raise ValueError("unexpected external analyzer")
        result = run(cmd, *args, **kwargs)
        if result.returncode not in (0, 1):
            failed.append(True)
        try:
            if not isinstance(json.loads(result.stdout), list):
                failed.append(True)
        except (ValueError, TypeError):
            failed.append(True)
        return result

    with patch.object(subprocess, "run", observe):
        result = scanner.scan_sources(sources)
    if failed:
        raise ValueError("incomplete Prefact tool scan")
    return result


def _prefact(root, selected, pa):
    from prefact.config import Config
    from prefact.scanner import Scanner

    cfg = Config.from_yaml(root / "prefact.yaml") if (root / "prefact.yaml").is_file() else Config()
    cfg.project_root = root
    cfg.dry_run = True
    cfg.exclude = list(cfg.exclude) + list(pa.EXCLUDES)
    scanner = Scanner(cfg)
    sources = {p: p.read_text(encoding="utf-8") for p in scanner.collect_files()
               if p.relative_to(root).as_posix() in selected and p.suffix == ".py"}
    by_file = defaultdict(list)
    for path, issues in _scan_sources(scanner, sources).items():
        by_file[path.relative_to(root).as_posix()].extend((i.rule_id, i.line) for i in issues)
    rules = Counter(rule for rows in by_file.values() for rule, _ in rows)
    return by_file, {"files": len(sources), "issues": sum(rules.values()), "rules": dict(rules)}


def _suggestions(result, tickets):
    # code2llm 0.5.183 chooses one arbitrary set member as the location
    # for a cross-function mutation. Unresolved nested scopes can make
    # even the count fluctuate. Count distinct known writers per file.
    signal = "code2llm_smell_shotgun_surgery"
    counts = Counter(t.signal for t in tickets if t.signal != signal)
    writers = defaultdict(set)
    for mutation in result.mutations:
        function = result.functions.get(mutation.scope)
        if function and function.file == mutation.file:
            writers[mutation.file, mutation.variable].add(mutation.scope)
    shared = sum(len(names) >= 5 for names in writers.values())
    if shared:
        counts[signal] = shared
    return dict(counts)


def _function_smells(result):
    # The analyzer also reports oversized modules as "god_function".
    return {s.context["function"]: s.context for s in result.smells
            if s.type == "god_function" and s.context.get("function") in result.functions}


def _measure(root, selected, pa, hashes, focus=None):
    from code2llm.core.analyzer import ProjectAnalyzer
    from code2llm.exporters.planfile_tickets import collect_planfile_tickets

    config = pa.build_config()
    # Deterministic order matters for metrics spanning multiple functions.
    config.performance.parallel_enabled = False
    analyzer = ProjectAnalyzer(config, root)
    inventory = [(str(root / name), selected[name]) for name in sorted(selected)]
    with patch.object(analyzer, "_collect_files", return_value=inventory):
        result = analyzer.analyze_project(str(root))
    if pa.source_errors(root, sorted(selected), result, config):
        raise ValueError("code2llm source errors")
    counts = _suggestions(result, collect_planfile_tickets(result))
    metrics = {"files": len(selected), "modules": len(result.modules), "functions": len(result.functions),
               "classes": len(result.classes), "suggestions": counts,
               "shared_mutation_scope": "five_distinct_resolved_functions_per_file"}
    scanned, groups = _duplicates(root, selected)
    issues, prefact = _prefact(root, selected, pa)
    metrics["redup"] = {"files": scanned, "groups": groups}
    metrics["prefact"] = prefact
    smells = _function_smells(result)
    targets, details = [], []
    for key, func in result.functions.items():
        name = Path(func.file).relative_to(root).as_posix()
        cc = int(func.complexity.get("cyclomatic_complexity", func.complexity.get("cc", 0)))
        signals = []
        if cc >= 15:
            signals.append("high_cc")
        if key in smells:
            signals.append("god_function")
        if name == focus and not func.is_method:
            details.append({"symbol": func.name, "line": func.line, "cc": cc})
        if not signals or not name.endswith(".py") or func.is_method:
            continue
        targets.append({"file": name, "symbol": func.name, "line": func.line, "cc": cc, "signals": signals,
                        "file_sha256": hashes[name],
                        "fan_out": int(result.metrics.get(key, {}).get("fan_out", 0)),
                        "mutations": smells.get(key, {}).get("mutations")})
    touched = {t["file"] for t in targets}
    return {"targets": targets, "metrics": metrics, "details": details,
            "issues": {k: v for k, v in issues.items() if k in touched}}


def _snapshot(root, versions, selected, hashes):
    return _hash(json.dumps([str(root), versions, selected, hashes], sort_keys=True).encode())


def inspect(root, previous, focus=None, expected=None):
    import project_analysis as pa

    versions = _tools(pa)
    selected, sources = _inventory(root, pa)
    hashes = {k: _hash(v) for k, v in sources.items()}
    snapshot = _snapshot(root, versions, selected, hashes)
    inputs = sources
    if focus is not None:
        if expected != snapshot or focus not in selected:
            raise ValueError("stale preview")
        inputs = {**sources, focus: Path("candidate.py").read_bytes()}
        hashes[focus] = _hash(inputs[focus])
        snapshot = _snapshot(root, versions, selected, hashes)
    if previous == snapshot:
        report = {"snapshot": snapshot, "unchanged": True}
    else:
        stage = Path.cwd() / "source"
        stage.mkdir(mode=0o700)
        for name, data in inputs.items():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            if name.endswith(".py"):
                compile(data, name, "exec", dont_inherit=True)
        report = _measure(stage, selected, pa, hashes, focus)
        report.update(snapshot=snapshot, providers=versions)
    if (selected, sources) != _inventory(root, pa) or versions != _tools(pa):
        raise ValueError("analysis inputs changed")
    return report


if __name__ == "__main__":
    try:
        observation = inspect(Path(sys.argv[1]), *sys.argv[2:])
    except (ImportError, OSError, SyntaxError, ValueError, RuntimeError) as error:
        # Never pass source, filenames, tracebacks or CLI diagnostics through to a model.
        reason = "check installed dependencies, source paths and project configuration"
        if isinstance(error, SyntaxError):
            reason = "source syntax error"
        elif isinstance(error, ImportError):
            reason = "missing or incompatible Projan libraries"
        elif str(error) in {
            "incomplete Prefact tool scan", "empty Projan inventory", "too many files",
            "project exceeds input limits", "expected unlinked regular files", "stale preview",
            "incomplete duplicate scan", "analysis inputs changed", "code2llm source errors",
        }:
            reason = str(error)
        Path("failure.json").write_text(json.dumps({"reason": reason}))
        raise SystemExit(2)
    Path("observation.json").write_text(json.dumps(observation, allow_nan=False), encoding="utf-8")
