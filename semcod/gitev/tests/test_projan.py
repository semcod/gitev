"""GitEv consumes pinned Python observations, never a project-authored prompt."""
import hashlib
import json
from pathlib import Path

import pytest
from gitev.projan import prepare, refresh

SOURCE = """def choose(x):
    if x < 0:
        return -1
    return x
"""
TEST = """from sample import choose

def test_sign():
    assert choose(-3) == -1
"""


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    (root / "sample.py").write_text(SOURCE)
    (root / "tests").mkdir()
    (root / "tests/test_sample.py").write_text(TEST)
    return root


def provider(root, *, cached, **_):
    """Minimal protocol fixture. Real provider checks run separately."""
    content = (root / "sample.py").read_bytes()
    key = hashlib.sha256(content).hexdigest()
    pin = hashlib.sha256((key + "toolset").encode()).hexdigest()
    if cached == pin:
        return {"snapshot": pin, "unchanged": True}
    return {
        "snapshot": pin, "providers": {"code2llm": "fixture"}, "metrics": {},
        "targets": [{
            "file": "sample.py", "symbol": "choose", "line": 1, "cc": 16,
            "signals": ["high_cc"], "file_sha256": key, "prefact": {}, "duplicates": [],
        }],
    }


@pytest.fixture
def setup(project, monkeypatch):
    monkeypatch.setattr("gitev.projan.refresh_state.analyze", provider)
    state = project.parent / "private"
    receipt = refresh(project, state)
    return state, receipt, {
        "target": receipt["candidates"][0]["id"], "snapshot": receipt["snapshot"],
        "tests": ["tests/test_sample.py"],
    }


def test_make_plan_without_promotion_or_duplicate_jobs(project, setup):
    state, first, opts = setup
    result = prepare(project, state, **opts)
    assert result["tool"] == "gitev" and result["stage"] == "planned"
    assert result["status"] == first["status"] == "clarify"
    assert result["publication_authorized"] is result["execution_authorized"] is False
    assert result["dispatched_count"] == 0 and not result["reused"]
    bundle = Path(result["bundle"])
    manifest = json.loads((bundle / "plan.json").read_bytes())
    job, = manifest["jobs"]
    assert job["mode"] == "function" and job["symbol"] == "choose"
    assert job["tests"]["unit"] == ["tests/test_sample.py::test_sign"]
    again = prepare(project, state, **opts)
    assert again["reused"] and again["bundle"] == result["bundle"]
    assert (project / "sample.py").read_text() == SOURCE
    assert not (project / "project").exists()
    assert first["candidates"][0]["source_sha256"] == hashlib.sha256(SOURCE.encode()).hexdigest()


def test_refuse_drift_unknown_targets_and_unrelated_tests(project, setup):
    state, _, opts = setup
    with pytest.raises(ValueError):
        prepare(project, state, **{**opts, "target": "other"})
    (project / "tests/test_sample.py").write_text("def test_nothing(): assert True\n")
    with pytest.raises(ValueError, match="test"):
        prepare(project, state, **opts)
    (project / "sample.py").write_text(SOURCE.replace("-1", "-2"))
    with pytest.raises(ValueError, match="stale"):
        prepare(project, state, **opts)


def test_refresh_never_executes_an_action_without_selection(project, setup):
    state, _, _ = setup
    result = refresh(project, state)
    assert result["cached"] and result["delta"]["added"] == []
    assert result["dispatched_count"] == 0
    assert result["approval_required"] and not result["publication_authorized"]
    assert not (state / "proposals").exists()


def test_test_edits_repin_the_plan_even_outside_production_scope(project, setup):
    state, _, opts = setup
    one = prepare(project, state, **opts)
    (project / "tests/test_sample.py").write_text(TEST + "\n# reviewed test\n")
    two = prepare(project, state, **opts)
    assert one["pin"] != two["pin"] and one["bundle"] != two["bundle"]
    assert refresh(project, state)["cached"]


def test_reuse_detects_tampering_and_symlinked_artifacts(project, setup):
    state, _, opts = setup
    bundle = Path(prepare(project, state, **opts)["bundle"])
    path = bundle / "plan.json"
    original = path.read_bytes()
    path.write_bytes(b"{}")
    with pytest.raises(ValueError, match="contents changed"):
        prepare(project, state, **opts)
    path.write_bytes(original)
    (bundle / "unexpected").symlink_to(project, target_is_directory=True)
    with pytest.raises(ValueError, match="invalid proposal"):
        prepare(project, state, **opts)


@pytest.mark.parametrize("tests", [[], "tests/test_sample.py", ["sample.py"], ["../test_out.py"]])
def test_unbounded_or_ambiguous_test_inputs_are_rejected(project, setup, tests):
    state, _, opts = setup
    with pytest.raises(ValueError):
        prepare(project, state, **{**opts, "tests": tests})
    assert not (state / "proposals").exists()


@pytest.mark.parametrize("extraction", [(1, 4, "_move"), (2, 8, "_bad"), (2, 3, "public"), (3, 3, "_nested")])
def test_extract_requires_private_helper_on_whole_internal_statements(project, setup, extraction):
    state, _, opts = setup
    with pytest.raises(ValueError):
        prepare(project, state, **opts, extraction=extraction)
    assert not (state / "proposals").exists()


def test_refuse_split_across_prompt_windows(project, monkeypatch):
    (project / "sample.py").write_text("def choose(x):\n" + "    x += 1\n" * 70 + "    return x\n")
    monkeypatch.setattr("gitev.projan.refresh_state.analyze", provider)
    state = project.parent / "private"
    snap = refresh(project, state)
    with pytest.raises(ValueError, match="split|complete"):
        prepare(project, state, target=snap["candidates"][0]["id"], snapshot=snap["snapshot"],
                tests=["tests/test_sample.py"])
    assert not (state / "proposals").exists()


def test_advisory_matching_can_exceed_single_plan_limits(tmp_path):
    from gitev.fingerprints import digest_bytes
    from gitev.projan.triage import check_tests, triage

    candidates, tests = [], []
    body = b"def choose(x):\n    return x\n"
    for i in range(513):
        name = f"module_{i}.py"
        (tmp_path / name).write_bytes(body)
        candidates.append({"id": digest_bytes(name.encode()), "symbol": "choose",
                           "file": name, "line": 1, "last": 2, "file_sha256": digest_bytes(body)})
    for i in range(101):
        name = f"test_module_{i}.py"
        (tmp_path / name).write_text(
            f"from module_{i % 100} import choose\ndef test_choose(): assert choose(1) == 1\n"
        )
        tests.append(name)

    result = triage(tmp_path, candidates, tests)
    assert result["counts"] == {"test_match": 100, "missing_test": 413}
    assert result["rows"][0]["test_count"] == 2
    assert result["rows"][0]["test_examples"] == ["test_module_0.py::test_choose", "test_module_100.py::test_choose"]
    assert triage(tmp_path, candidates, list(reversed(tests))) == result
    with pytest.raises(ValueError):
        check_tests(tests)

    (tmp_path / "module_512.py").write_bytes(body + b"# changed\n")
    with pytest.raises(ValueError, match="source changed"):
        triage(tmp_path, candidates, tests)


def test_triage_rechecks_tests_on_each_cache_hit_without_writing_a_plan(project, setup):
    state, first, opts = setup
    one = refresh(project, state, tests=opts["tests"])
    assert one["cached"] and one["snapshot"] == first["snapshot"]
    good = one["triage"]
    assert good["counts"] == {"test_match": 1}
    assert good["rows"][0]["test_examples"] == ["tests/test_sample.py::test_sign"]
    (project / "tests/test_sample.py").write_text("def test_other(): assert True\n")
    two = refresh(project, state, tests=opts["tests"])
    assert two["cached"] and two["triage"]["counts"] == {"missing_test": 1}
    assert good["tests_sha256"] != two["triage"]["tests_sha256"]
    assert two["dispatched_count"] == 0 and not (state / "proposals").exists()


@pytest.mark.parametrize("body", [
    "    get = lambda: x\n    x += 1\n    return get()\n",
    "    with ctx():\n        x += 1\n    return x\n",
    "    def get(): return x\n    x += 1\n    return get()\n",
    "    get = (x for _ in range(1))\n    x += 1\n    return next(get)\n",
])
def test_extraction_does_not_move_bindings_across_other_scopes(project, setup, body):
    state, _, opts = setup
    (project / "sample.py").write_text("def choose(x):\n" + body)
    opts["snapshot"] = refresh(project, state)["snapshot"]
    with pytest.raises(ValueError, match="separate review"):
        prepare(project, state, **opts, extraction=(2, 2, "_helper"))
    assert not (state / "proposals").exists()


def test_execute_no_tool_from_project_even_if_explicit(project):
    from gitev.projan.refresh_state import analyze

    binary = project / "python"
    marker = project / "called"
    binary.write_text(f"#!/bin/sh\ntouch {marker}\n")
    binary.chmod(0o700)
    with pytest.raises(ValueError, match="trusted executable"):
        analyze(project, state=project.parent, python=binary, cached="", ruff=None)
    assert not marker.exists()


@pytest.mark.parametrize("source", [
    "from unrelated import choose\n\ndef test_other(): assert choose(2) == 2\n",
    "from sample import choose\n\ndef test_other(): assert choose is not None\n",
    "from sample import choose\n\ndef test_other(choose): assert choose(2) == 2\n",
    "from sample import choose\n\ndef test_other():\n    choose = str\n    assert choose(2) == '2'\n",
])
def test_name_coincidence_is_not_evidence_of_a_call(project, setup, source):
    state, _, opts = setup
    (project / "tests/test_sample.py").write_text(source)
    result = refresh(project, state, tests=opts["tests"])
    assert result["triage"]["counts"] == {"missing_test": 1}
    with pytest.raises(ValueError, match="focused"):
        prepare(project, state, **opts)


def test_explicit_module_alias_qualifies_and_replay_stays_local(project, setup):
    state, _, opts = setup
    test = "import sample as mod\n\ndef test_one(): assert mod.choose(1) == 1\n"
    (project / "tests/test_sample.py").write_text(test)
    result = prepare(project, state, **opts)
    assert result["focused_tests"] == ["tests/test_sample.py::test_one"]
