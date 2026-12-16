import json
import os

import pytest

from gitev.slm import plan
from gitev.slm.__main__ import main


def build(root, targets, directory="bundle", **kw):
    output = root / directory
    summary = plan(root, output, targets, **kw)
    result = json.loads((output / "plan.json").read_bytes())
    assert len(result["jobs"]) == summary["jobs"]
    return result


def prompt(root, job, directory="bundle"):
    raw = (root / directory / "jobs" / job["id"] / "messages.json").read_bytes()
    assert len(raw) == job["bytes"]
    return json.loads(raw)[1]["content"]


def test_large_file_one_range_private_and_stable(tmp_path):
    path = tmp_path / "café name.py"
    path.write_text("# irrelevant\n" * 15000 + "def inc(x):\n    return x+1\n")
    target = (path.name + "#L15001-L15002", "Simplify")
    job, = build(tmp_path, [target, target])["jobs"]
    assert job["uri"].startswith("gitev://source/caf%C3%A9%20name.py?sha256=")
    assert job["uri"].endswith("#L15001-L15002")
    assert job["urn"].startswith("urn:gitev:slice:")
    assert "irrelevant" not in prompt(tmp_path, job)
    assert job["bytes"] < 1000
    assert (tmp_path / "bundle").stat().st_mode & 0o077 == 0
    again, = build(tmp_path, [(job["uri"], "Simplify")], "other")["jobs"]
    assert again == job
    path.write_text(path.read_text() + "# drift")
    with pytest.raises(ValueError, match="stale"):
        build(tmp_path, [(job["uri"], "Simplify")], "next")


def test_budgeted_statement_groups_and_indivisible_blocks(tmp_path):
    path = tmp_path / "logic.py"
    path.write_text("def f(x):\n    a = x\n    b = a\n    c = b\n    return c\n")
    jobs = build(tmp_path, [(path.name, "Optimize")], line_limit=2)["jobs"]
    assert [(j["first"], j["last"]) for j in jobs] == [(2, 3), (4, 5)]
    assert "def f(x)" in prompt(tmp_path, jobs[1])
    assert "a = x" not in prompt(tmp_path, jobs[1])
    path.write_text("def f(x):\n    if x:\n        return x\n")
    with pytest.raises(ValueError, match="indivisible"):
        build(tmp_path, [(path.name, "Optimize")], "bad", line_limit=1)
    with pytest.raises(ValueError):
        build(tmp_path, [("logic.py#L3", "Optimize")], "partial")
    with pytest.raises(ValueError):
        build(tmp_path, [(path.name, "ż" * 400)], "huge", byte_limit=800)
    assert not (tmp_path / "huge").exists()


def test_explicit_tests_alias_contexts_examples_and_fallback(tmp_path):
    (tmp_path / "logic.py").write_text("def hit(x):\n    return x\n\ndef other(): return 1\n")
    (tmp_path / "test_api.py").write_text(
        "from logic import hit, hit as go\n"
        "def test_a(): assert go(1) == 1\n"
        "def test_b(): assert hit(3) == 3, 'private'\n"
        "def test_c(): assert hit(read_secret()) == 3\n"
        "def test_x(): pass\n")
    (tmp_path / "test_e2e.py").write_text("class TestApp:\n    def test_api(self): run_app()\n")
    context = {"2": ["test_e2e.py::TestApp::test_api[v1]|run", "../../x.py::bad", "-x"]}
    kw = dict(tests=["test_e2e.py", "test_api.py"])
    targets = [("logic.py", "Simplify")]
    for field in ("contexts", "line_to_tests"):
        result = build(tmp_path, targets, field, **kw, examples=True,
                       coverage={"files": {"logic.py": {field: context}}})
        job, other = result["jobs"]
        tests = job["tests"]
        assert tests["unit"] == [f"test_api.py::test_{name}" for name in "abc"]
        assert tests["e2e"] == tests["coverage_hits"] == ["test_e2e.py::TestApp::test_api"]
        assert not other["tests"]["unit"]
        text = prompt(tmp_path, job, field)
        assert "hit(3) == 3" in text
        assert "private" not in text and "read_secret" not in text
        assert result["checks"]["full_suite_required"]
        assert not result["checks"]["publication_authorized"]
    job = build(tmp_path, targets, **kw)["jobs"][0]
    assert "hit(3)" not in prompt(tmp_path, job)
    assert build(tmp_path, targets, "empty")["checks"]["missing"] == ["unit", "e2e"]


def test_retry_changes_only_one_request(tmp_path):
    (tmp_path / "x.py").write_text("def a(): pass\ndef b(): pass\n")
    targets = [("x.py", "Clean up")]
    a, b = build(tmp_path, targets)["jobs"]
    c, d = build(tmp_path, targets, "retry", retry=(a["urn"], "scope"))["jobs"]
    assert a["urn"] == c["urn"] and a["id"] != c["id"] and b == d
    assert "INSIDE" in prompt(tmp_path, c, "retry")
    with pytest.raises(ValueError):
        build(tmp_path, targets, "unknown", retry=("wrong", "test"))
    with pytest.raises(ValueError):
        build(tmp_path, targets, "raw", retry=(a["urn"], "untrusted log"))


def test_unsafe_inputs_and_overlaps(tmp_path):
    path = tmp_path / "x.py"
    path.write_text("def a():\n    return 3\n")
    (tmp_path / "link.py").symlink_to(path)
    for target in ("../x.py", ".x.py", str(path), "link.py", "x.py#L0", "x.py#L2-L1",
                   "x.py#L3", "x.py#L1-L5", "x.py#L1", "x.py#L1-L2#L3"):
        with pytest.raises((ValueError, OSError)):
            build(tmp_path, [(target, "Simplify")])
    with pytest.raises(ValueError, match="overlap"):
        build(tmp_path, [("x.py", "A"), ("x.py#L2", "B")])
    with pytest.raises(ValueError):
        build(tmp_path, [("x.py", "Fix")], tests=["x.py"])
    os.link(path, tmp_path / "hard.py")
    with pytest.raises(ValueError):
        build(tmp_path, [("x.py", "Fix")])


def test_cli_plan(tmp_path, capsys):
    (tmp_path / "x.py").write_text("def f(): pass\n")
    main(["plan", "--target", "x.py", "Simplify", "--root", str(tmp_path),
          "--out", str(tmp_path / "bundle")])
    assert json.loads(capsys.readouterr().out)["jobs"] == 1


def test_prompts_never_mix_homonyms_and_plan_is_bounded(tmp_path):
    for name in ("left", "right"):
        (tmp_path / f"{name}.py").write_text("def same(x): return x\n")
    (tmp_path / "test_left.py").write_text(
        "from left import same\n"
        "def test_same(): assert same('left-side') == 'left-side'\n")
    goals = [("right.py", "Review"), ("left.py", "Improve")]
    result = build(tmp_path, goals, tests=["test_left.py"], examples=True)
    left, right = result["jobs"]
    assert "left-side" in prompt(tmp_path, left)
    assert "left-side" not in prompt(tmp_path, right)
    with pytest.raises(ValueError, match="coverage"):
        build(tmp_path, goals, "bad", coverage={"files": {"left.py": {"contexts": {"1": 4}}}})
    (tmp_path / "big.py").write_text("".join(f"def f{i}(): pass\n" for i in range(513)))
    with pytest.raises(ValueError, match="512"):
        build(tmp_path, [("big.py", "Review")], "cap")


def test_retry_specifies_the_exact_first_line(tmp_path):
    (tmp_path / "logic.py").write_text("def parse(value):\n    return value\n")
    goals = [("logic.py", "Parse an ID")]
    job, = build(tmp_path, goals)["jobs"]
    again, = build(tmp_path, goals, "retry", retry=[job["urn"], "scope"])["jobs"]
    assert prompt(tmp_path, again, "retry").endswith("must be:\ndef parse(value):")
