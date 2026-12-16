import json
import subprocess

import pytest

from gitev.slm import plan, preview, stage

LOGIC = "from pkg.util import one\n\ndef a(x):\n    return x + one()\n"


def prepare(root, git=False):
    (root / "pkg").mkdir()
    (root / "pkg/__init__.py").write_text("")
    (root / "pkg/util.py").write_text("def one():\n    return 1\n")
    (root / "pkg/calc.py").write_text(LOGIC)
    (root / "tests").mkdir()
    (root / "tests/test_calc.py").write_text("from pkg.calc import a\n\ndef test_a(): assert a(1) == 2\n")
    if git:
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    result = plan(root, root / ".jobs", [("pkg/calc.py", "Simplify")], tests=["tests/test_calc.py"])
    (job,) = json.loads((root / ".jobs/plan.json").read_text())["jobs"]
    (root / ".replies").mkdir()
    (root / ".replies" / (job["id"] + ".txt")).write_text("def a(x):\n    return one() + x")
    preview(root, root / ".jobs", result["pin"], root / ".replies", root / ".probe")
    return result["pin"]


@pytest.mark.parametrize("git", [False, True])
def test_stage_copies_tracked_tree_and_overlays_candidate(tmp_path, git):
    pin = prepare(tmp_path, git)
    out = tmp_path.parent / (tmp_path.name + "-stage")
    result = stage(tmp_path, tmp_path / ".jobs", pin, tmp_path / ".probe", out)
    assert result["source"] == ("git" if git else "walk") and result["changed"] == ["pkg/calc.py"]
    assert (out / "pkg/util.py").read_text() == "def one():\n    return 1\n"
    assert "return one() + x" in (out / "pkg/calc.py").read_text()
    assert (tmp_path / "pkg/calc.py").read_text() == LOGIC
    assert not (out / ".jobs").exists()
    ran = subprocess.run(["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_calc.py"],
                         cwd=out, capture_output=True, text=True)
    assert ran.returncode == 0, ran.stdout


def test_stage_refuses_drift_other_pin_and_tampered_preview(tmp_path):
    pin = prepare(tmp_path)
    with pytest.raises(ValueError):
        stage(tmp_path, tmp_path / ".jobs", "0" * 64, tmp_path / ".probe", tmp_path / "s1")
    (tmp_path / ".probe/candidate/pkg/calc.py").write_text("def a(x):\n    return (")
    with pytest.raises(SyntaxError):
        stage(tmp_path, tmp_path / ".jobs", pin, tmp_path / ".probe", tmp_path / "s2")
    (tmp_path / ".probe/baseline/pkg/calc.py").write_text("# other")
    with pytest.raises(ValueError):
        stage(tmp_path, tmp_path / ".jobs", pin, tmp_path / ".probe", tmp_path / "s3")
    (tmp_path / "pkg/calc.py").write_text(LOGIC + "# drift\n")
    with pytest.raises(ValueError):
        stage(tmp_path, tmp_path / ".jobs", pin, tmp_path / ".probe", tmp_path / "s4")
    assert not any((tmp_path / n).exists() for n in ("s1", "s2", "s3", "s4"))
