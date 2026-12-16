import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gitev.slm import plan, preview

PACKAGE = str(Path(__file__).resolve().parents[1])
LOGIC = ("def a(x):\n    try:\n        import fastopt\n    except ImportError:\n        return x + 1\n"
         "    return fastopt.inc(x)\n")


def prepare(root, **kw):
    (root / "calc.py").write_text(LOGIC)
    (root / "test_calc.py").write_text("from calc import a\n\ndef test_a(): assert a(1) == 2\n")
    (root / "fastopt").mkdir()
    (root / "fastopt/__init__.py").write_text("def inc(x):\n    return x + 1\n")
    result = plan(root, root / "jobs", [("calc.py", "Simplify")], tests=["test_calc.py"], **kw)
    return result, json.loads((root / "jobs/plan.json").read_text())


def test_plan_adds_one_blocked_run_per_optional_package(tmp_path):
    _, manifest = prepare(tmp_path, optional=["fastopt", "fastopt"])
    (matrix,) = manifest["checks"]["dependency_matrix"]
    assert matrix["blocked"] == ["fastopt"] and matrix["env"] == {"GITEV_BLOCK_MODULES": "fastopt"}
    assert matrix["argv"][:6] == ["python", "-m", "pytest", "-q", "-p", "gitev.slm.block"]
    assert matrix["argv"][-1] == "test_calc.py::test_a"
    assert manifest["jobs"][0]["optional"] == ["fastopt"]


def test_preview_reproduces_the_matrix_and_plain_plans_have_none(tmp_path):
    result, manifest = prepare(tmp_path, optional=["fastopt"])
    (tmp_path / "replies").mkdir()
    (tmp_path / "replies" / (manifest["jobs"][0]["id"] + ".txt")).write_text("KEEP")
    checks = preview(tmp_path, tmp_path / "jobs", result["pin"], tmp_path / "replies", tmp_path / "probe")
    assert checks["dependency_matrix"] == manifest["checks"]["dependency_matrix"]
    other = tmp_path / "plain"
    other.mkdir()
    assert "dependency_matrix" not in prepare(other)[1]["checks"]


@pytest.mark.parametrize("bad", ["a.b", "", "1x", "x;y"])
def test_optional_names_are_top_level_packages(tmp_path, bad):
    with pytest.raises(ValueError):
        prepare(tmp_path, optional=[bad])


def run(root, code_or_args, blocked):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(root), PACKAGE]), "GITEV_BLOCK_MODULES": blocked}
    return subprocess.run([sys.executable, *code_or_args], cwd=root, env=env, capture_output=True, text=True)


def test_plugin_blocks_package_and_fallback_runs(tmp_path):
    prepare(tmp_path)
    probe = run(tmp_path, ["-c", "import gitev.slm.block\nimport fastopt.sub"], "fastopt")
    assert probe.returncode == 1 and "blocked by GitEv dependency matrix" in probe.stderr
    (tmp_path / "test_path.py").write_text(
        "import calc\n\ndef test_fallback():\n    import sys\n    assert calc.a(1) == 2 and 'fastopt' not in sys.modules\n")
    ok = run(tmp_path, ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "gitev.slm.block", "test_path.py"], "fastopt")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    (tmp_path / "test_needs.py").write_text("def test_needs():\n    import fastopt\n")
    bad = run(tmp_path, ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "gitev.slm.block", "test_needs.py"], "fastopt")
    assert bad.returncode == 1 and "blocked by GitEv" in bad.stdout
