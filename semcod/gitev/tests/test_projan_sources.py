"""Snapshot protocol tests plus live coverage with an explicitly supplied Projan interpreter."""
import ast
import os
import sys
import tempfile
import types
from pathlib import Path

import pytest
from gitev.projan import _providers, prepare, refresh

PYTHON = os.environ.get("GITEV_PROJAN_PYTHON")
SOURCE = ("def select_item(x):\n"
          + "".join(f"    if x == {i}:\n        return {i + 1}\n" for i in range(16))
          + "    return 0\n\nraise RuntimeError('the analyzer must never import this module')\n")


def _analyze_fixture(root, *, cached, state, preview=None, **options):
    """Run the actual snapshot and overlay code in a one-file fixture."""
    with tempfile.TemporaryDirectory(dir=state) as work, pytest.MonkeyPatch.context() as patch:
        patch.chdir(work)
        args = ()
        if preview is not None:
            name, expected, data = preview
            Path("candidate.py").write_bytes(data)
            args = name, expected
        try:
            return _providers.inspect(root, cached, *args)
        except (ValueError, SyntaxError) as exc:
            raise ValueError("incomplete analysis") from exc


def _inventory_fixture(root, pa):
    if not (root / "choose.py").exists():
        raise ValueError("no selection")
    return {"choose.py": "choose"}, {"choose.py": (root / "choose.py").read_bytes()}


def _measure_fixture(root, selected, pa, hashes, focus=None):
    data = (root / "choose.py").read_bytes()
    assert hashes["choose.py"] == _providers._hash(data)
    functions = [node for node in ast.parse(data).body if isinstance(node, ast.FunctionDef)]
    rows = [{"symbol": fn.name, "line": fn.lineno, "cc": 1 + sum(isinstance(n, ast.If) for n in ast.walk(fn))}
            for fn in functions]
    return {
        "targets": [{**r, "file": "choose.py", "file_sha256": _providers._hash(data), "signals": ["high_cc"]}
                    for r in rows if r["cc"] >= 15],
        "metrics": {"files": 1, "modules": 1, "prefact": {"files": 1, "rules": {}},
                    "redup": {"files": 1, "groups": []}, "suggestions": {}},
        "details": rows,
    }


@pytest.fixture(params=["fixture"] + (["installed"] if PYTHON else []))
def interpreter(request, monkeypatch):
    """Always test the protocol. An explicit interpreter adds the live library matrix."""
    if request.param == "installed":
        return Path(PYTHON)
    monkeypatch.setitem(sys.modules, "project_analysis", types.ModuleType("project_analysis"))
    monkeypatch.setattr(_providers, "_tools", lambda pa: {"ruff": None, "source": "fixture"})
    monkeypatch.setattr(_providers, "_inventory", _inventory_fixture)
    monkeypatch.setattr(_providers, "_measure", _measure_fixture)
    monkeypatch.setattr("gitev.projan.refresh_state.analyze", _analyze_fixture)
    monkeypatch.setattr("gitev.projan.assessment.analyze", _analyze_fixture)
    return Path(sys.executable)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / ".worktrees" / "ticket" / "target"
    root.mkdir(parents=True)
    (root / "choose.py").write_text(SOURCE)
    (root / "project").mkdir()
    (root / "project/analysis.toon.yaml").write_text("REFACTOR[0]:\n")
    (root / "tests").mkdir()
    (root / "tests/test_choose.py").write_text(
        "from choose import select_item\n\ndef test_zero():\n    assert select_item(0) == 1\n")
    return root, tmp_path / "observer"


def test_recompute_from_library_on_real_source_edit(repo, interpreter):
    root, state = repo
    path = root / "choose.py"
    first = refresh(root, state, python=interpreter)
    only, = first["candidates"]
    assert only["cc"] >= 15 and only["symbol"] == "select_item"
    assert first["metrics"]["files"] == first["metrics"]["modules"] == 1
    assert first["metrics"]["prefact"]["files"] == first["metrics"]["redup"]["files"] == 1
    assert first["providers"]["ruff"] is None
    (root / "project/analysis.toon.yaml").write_text("REFACTOR[1]:\n  malicious_target\n")
    assert refresh(root, state, python=interpreter)["cached"]
    assert refresh(root, state, python=interpreter, force=True)["candidates"] == [only]

    old = path.stat()
    path.write_text(SOURCE.replace("return 1\n", "return 9\n"))
    os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns))
    assert path.stat().st_size == old.st_size
    second = refresh(root, state, python=interpreter)
    assert not second["cached"] and second["delta"]["updated"] == [only["id"]]
    with pytest.raises(ValueError, match="stale"):
        prepare(root, state, target=only["id"], snapshot=first["snapshot"],
                tests=["tests/test_choose.py"], python=interpreter)

    path.write_text("def select_item(x):\n    return x\n")
    latest = refresh(root, state, python=interpreter)
    assert latest["status"] == "no_work"
    assert latest["delta"]["retired"] == [only["id"]] and latest["candidates"] == []
    path.write_text(SOURCE)
    restored = refresh(root, state, python=interpreter)
    assert restored["snapshot"] == first["snapshot"] and restored["candidates"] == [only]
    assert not (state / "proposals").exists()
    assert sorted(p.name for p in root.iterdir()) == ["choose.py", "project", "tests"]


def test_stale_plan_does_not_consume_the_next_refresh_delta(repo, interpreter):
    root, state = repo
    first = refresh(root, state, python=interpreter)
    only, = first["candidates"]
    saved = (state / "current.json").read_bytes()
    (root / "choose.py").write_text("def select_item(x):\n    return x + 1\n")

    with pytest.raises(ValueError, match="stale snapshot"):
        prepare(root, state, target=only["id"], snapshot=first["snapshot"],
                tests=["tests/test_choose.py"], python=interpreter)
    assert (state / "current.json").read_bytes() == saved
    fresh = refresh(root, state, python=interpreter)
    assert not fresh["cached"] and fresh["status"] == "no_work"
    assert fresh["delta"]["retired"] == [only["id"]]
    assert not any(refresh(root, state, python=interpreter)["delta"].values())


def test_incomplete_or_empty_selection_cannot_retire_a_live_finding(repo, interpreter):
    root, state = repo
    path = root / "choose.py"
    assert refresh(root, state, python=interpreter)["candidates"]
    previous = (state / "current.json").read_bytes()
    path.write_text("def broken(:\n")
    with pytest.raises(ValueError, match="incomplete"):
        refresh(root, state, python=interpreter)
    assert previous == (state / "current.json").read_bytes()
    path.unlink()
    with pytest.raises(ValueError, match="incomplete"):
        refresh(root, state, python=interpreter)
    assert previous == (state / "current.json").read_bytes()


def test_preview_is_measured_but_does_not_replace_live_metrics(repo, interpreter):
    root, state = repo
    observed = refresh(root, state, python=interpreter)
    target, = observed["candidates"]
    before = (state / "current.json").read_bytes()
    result = prepare(root, state, python=interpreter, target=target["id"], snapshot=observed["snapshot"],
                     tests=["tests/test_choose.py"], extraction=(2, 17, "_first_half"))
    assert not result["execution_authorized"]
    assert result["test_evidence"] == "static_only"
    assert result["assessment"]["behavior_verified"] is False
    assert result["assessment"]["preview_snapshot"] != observed["snapshot"]
    assert {f["symbol"] for f in result["assessment"]["functions_after"]} == {"select_item", "_first_half"}
    assert (Path(result["extraction"]).parent / "assessment.json").exists()
    assert (root / "choose.py").read_text() == SOURCE
    assert (state / "current.json").read_bytes() == before


def test_provider_package_implementation_affects_digest_without_a_release(tmp_path, monkeypatch):
    pkg = tmp_path / "package"
    pkg.mkdir()
    init = pkg / "__init__.py"
    init.write_text("__version__ = '1.0'\n")
    source = pkg / "engine.py"
    source.write_text("LIMIT = 5\n")
    monkeypatch.setattr(_providers, "find_spec", lambda name: types.SimpleNamespace(origin=init))
    before = _providers._library_hash("fixture")
    source.write_text("LIMIT = 6\n")
    assert _providers._library_hash("fixture") != before


def test_reject_mid_scan_mutation(repo, monkeypatch):
    root, state = repo
    state.mkdir()
    monkeypatch.setitem(sys.modules, "project_analysis", types.ModuleType("project_analysis"))
    monkeypatch.setattr(_providers, "_tools", lambda pa: {"source": "fixture"})
    monkeypatch.setattr(_providers, "_inventory", _inventory_fixture)

    def inconsistent(*args):
        (root / "choose.py").write_text(SOURCE + "# edited concurrently")
        return _measure_fixture(*args)

    monkeypatch.setattr(_providers, "_measure", inconsistent)
    with pytest.raises(ValueError, match="incomplete"):
        _analyze_fixture(root, cached="", state=state)
    assert not (state / "current.json").exists()


@pytest.mark.parametrize(("exitcode", "output"), [(2, "[]"), (0, "not json"), (1, "{}")])
def test_prefact_cannot_silently_hide_a_ruff_failure(monkeypatch, exitcode, output):
    import subprocess

    def fake(*args, **kwargs):
        return subprocess.CompletedProcess(args, exitcode, stdout=output)

    class Scanner:
        def scan_sources(self, sources):
            subprocess.run(["ruff", "check", "--no-fix"], check=False)
            return {}

    monkeypatch.setattr(subprocess, "run", fake)
    with pytest.raises(ValueError, match="incomplete Prefact"):
        _providers._scan_sources(Scanner(), {})


def test_unresolved_nested_mutation_scopes_cannot_change_counts():
    signal = "code2llm_smell_shotgun_surgery"
    names = [f"module.func{i}" for i in range(5)]
    functions = {name: types.SimpleNamespace(file="module.py") for name in names}
    rows = [types.SimpleNamespace(scope=name, file="module.py", variable="result")
            for name in [*names, names[0], "module.inner"]]
    result = types.SimpleNamespace(functions=functions, mutations=rows)
    other = types.SimpleNamespace(signal="code2llm_cc")
    expected = {"code2llm_cc": 1, signal: 1}
    assert _providers._suggestions(result, [other]) == expected
    rows.reverse()
    assert _providers._suggestions(result, [other, types.SimpleNamespace(signal=signal)]) == expected
    functions[names[-1]].file = "other.py"
    assert _providers._suggestions(result, [other]) == {"code2llm_cc": 1}


def test_god_module_is_not_an_individual_function():
    flag = types.SimpleNamespace(type="god_function", context={"functions": 43, "classes": 3})
    target = types.SimpleNamespace(type="god_function", context={"function": "sample.one"})
    result = types.SimpleNamespace(functions={"sample.one": object()}, smells=[flag, target])
    assert _providers._function_smells(result) == {"sample.one": target.context}


def test_inventory_uses_one_budget_for_configuration_and_selected_sources(tmp_path, monkeypatch):
    path = tmp_path / "module.py"
    path.write_bytes(b"x = 1")
    (tmp_path / ".gitignore").write_bytes(b"docs")
    monkeypatch.setattr(_providers, "_project_files", lambda *_: [(str(path), "module")])
    monkeypatch.setattr(_providers, "MAX_BYTES", 9)
    files, sources = _providers._inventory(tmp_path, None)
    assert files == {"module.py": "module"} and sum(map(len, sources.values())) == 9
    monkeypatch.setattr(_providers, "MAX_BYTES", 8)
    with pytest.raises(ValueError, match="input limits"):
        _providers._inventory(tmp_path, None)
    monkeypatch.setattr(_providers, "MAX_BYTES", 9)
    monkeypatch.setattr(_providers, "MAX_FILE", 4)
    with pytest.raises(ValueError, match="input limits"):
        _providers._inventory(tmp_path, None)


def test_source_reader_rejects_external_links_and_hard_link_aliases(tmp_path):
    source = tmp_path / "a.py"
    source.write_text("x = 0")
    symlink = tmp_path / "alias.py"
    symlink.symlink_to(source)
    with pytest.raises(ValueError, match="unlinked"):
        _providers._source_bytes(symlink, 64)
    (tmp_path / "linked.py").hardlink_to(source)
    with pytest.raises(ValueError, match="unlinked"):
        _providers._source_bytes(source, 64)
