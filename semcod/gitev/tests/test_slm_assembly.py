import json

import pytest

from gitev.slm import plan, preview
from gitev.slm.preview import replace

LOGIC = "def a(x):\n    return x + 1\n\ndef b(x):\n    return x * 2\n"


def prepare(root, code=LOGIC, **kw):
    (root / "calc.py").write_bytes(code.encode())
    (root / "test_calc.py").write_text("def test_a(): assert a(1) == 2\n")
    (root / "test_e2e.py").write_text("def test_path(): assert b(1) == 2\n")
    (root / "helper.py").write_text("# explicit support\n")
    (root / "private.py").write_text("SECRET = 'never copy'\n")
    (root / "replies").mkdir()
    result = plan(root, root / "jobs", [("calc.py", "Simplify")],
                  tests=["test_calc.py", "test_e2e.py"], support=["helper.py"], **kw)
    data = json.loads((root / "jobs/plan.json").read_bytes())
    args = root, root / "jobs", result["pin"], root / "replies", root / "probe"
    return args, data["jobs"]


def answer(root, job, text):
    path = root / "replies" / (job["id"] + ".txt")
    path.write_text(text)
    return path


def test_composition_is_preview_only_and_preserves_line_offsets(tmp_path):
    args, (a, b) = prepare(tmp_path)
    answer(tmp_path, b, "def b(x):\n    return x + x\n")
    answer(tmp_path, a, "def a(x):\n    step = 1\n    return x + step")
    report = preview(*args)
    assert report["changed"] == ["calc.py"]
    assert report["missing"] == [] and report["full_suite_required"]
    assert report["focused_argv"]["unit"][-1] == "test_calc.py::test_a"
    assert report["focused_argv"]["e2e"][-1] == "test_e2e.py::test_path"
    assert (tmp_path / "calc.py").read_text() == (args[-1] / "baseline/calc.py").read_text() == LOGIC
    after = args[-1] / "candidate"
    assert (after / "calc.py").read_text() == LOGIC.replace(
        "return x + 1", "step = 1\n    return x + step").replace("x * 2", "x + x")
    assert set(p.name for p in after.iterdir()) == {"calc.py", "helper.py", "test_calc.py", "test_e2e.py"}
    with pytest.raises(FileExistsError):
        preview(*args)


def test_one_urn_does_not_require_other_answers(tmp_path):
    args, (a, _) = prepare(tmp_path)
    answer(tmp_path, a, "KEEP")
    result = preview(*args, only=a["urn"])
    assert not result["changed"] and result["missing"] == ["e2e"]
    assert not (args[-1] / "candidate/test_e2e.py").exists()
    with pytest.raises(ValueError):
        preview(*args, only="wrong")


@pytest.mark.parametrize("bad", [
    "def a(y): return y", "def z(x): return x", "import re\ndef a(x): return x",
    "def a(x): return x\nraise Exception()", "@decorator\ndef a(x): pass",
    "def a(x):\n    break", "def a(x):\n    return (", "", "x" * 8193,
])
def test_reject_escape_contract_drift_and_invalid_code(tmp_path, bad):
    args, (a, b) = prepare(tmp_path)
    answer(tmp_path, a, bad)
    answer(tmp_path, b, "KEEP")
    with pytest.raises((ValueError, SyntaxError)):
        preview(*args)
    assert not args[-1].exists()
    assert (tmp_path / "calc.py").read_text() == LOGIC


@pytest.mark.parametrize("file", ["calc.py", "test_calc.py", "helper.py", "plan", "messages", "link"])
def test_verify_before_staging(tmp_path, file):
    args, (a, b) = prepare(tmp_path)
    reply = answer(tmp_path, a, "KEEP")
    answer(tmp_path, b, "KEEP")
    if file == "plan":
        (args[1] / "plan.json").write_text("{}")
    elif file == "messages":
        (args[1] / "jobs" / a["id"] / "messages.json").write_text("[]")
    elif file == "link":
        reply.unlink()
        reply.symlink_to(tmp_path / "private.py")
    else:
        (tmp_path / file).write_text("# drift")
    with pytest.raises(ValueError):
        preview(*args)
    assert not args[-1].exists()


def test_decorated_method_with_crlf(tmp_path):
    body = "    @staticmethod\r\n    async def work(x):\r\n        return x"
    args, (job,) = prepare(tmp_path, "class Tool:\r\n" + body)
    assert job["symbol"] == "Tool.work"
    assert job["first"] == 2
    answer(tmp_path, job, body.replace("\r\n", "\n").replace("return x", "return 2*x"))
    preview(*args)
    result = (args[-1] / "candidate/calc.py").read_bytes()
    assert result == (tmp_path / "calc.py").read_bytes().replace(b"return x", b"return 2*x")


def test_statement_replacements_cannot_escape_or_absorb_neighbors(tmp_path):
    code = "def a(x):\n    n = x\n    x = n + 1\n    return x\n"
    args, (a, b, c) = prepare(tmp_path, code, line_limit=1)
    for bad in ["    pass\noutside = 1", "    if True:", "    n = x\n    if x:\n        pass\nelse: pass"]:
        with pytest.raises((ValueError, SyntaxError)):
            replace(code.encode(), [(a, bad)])
    answer(tmp_path, a, "    n = int(x)")
    answer(tmp_path, b, "    x = n\n    x += 1")
    answer(tmp_path, c, "KEEP")
    preview(*args)
    assert (args[-1] / "candidate/calc.py").read_text().endswith("    x += 1\n    return x\n")


def test_two_files_preview_cli_preserves_untouched_lines(tmp_path, capsys):
    from gitev.slm.__main__ import main

    for name in ("first", "second"):
        (tmp_path / f"{name}.py").write_text(f"# {name}\n" + LOGIC)
    bundle = tmp_path / "plan"
    receipt = plan(tmp_path, bundle, [(name + ".py#L3", "Improve") for name in ("first", "second")])
    jobs = json.loads((bundle / "plan.json").read_bytes())["jobs"]
    (tmp_path / "replies").mkdir()
    for job in jobs:
        answer(tmp_path, job, "    return 1 + x")
    main(["preview", "--root", str(tmp_path), "--out", str(tmp_path / "result"),
          "--bundle", str(bundle), "--pin", receipt["pin"], "--replies", str(tmp_path / "replies")])
    result = json.loads(capsys.readouterr().out)
    assert result["changed"] == ["first.py", "second.py"]
    assert result["missing"] == ["unit", "e2e"]
    for path in result["changed"]:
        expected = (tmp_path / path).read_text().replace("x + 1", "1 + x")
        assert (tmp_path / "result/candidate" / path).read_text() == expected


def test_fenced_reply_is_unwrapped_and_reported(tmp_path):
    args, (a, b) = prepare(tmp_path)
    answer(tmp_path, a, "```python\ndef a(x):\n    return x + 2\n```\n")
    answer(tmp_path, b, "KEEP")
    preview(*args)
    assert "return x + 2" in (args[-1] / "candidate/calc.py").read_text()
    checks = json.loads((args[-1] / "checks.json").read_text())
    assert {"code": "markdown-fence-stripped", "urn": a["urn"]} in checks["warnings"]


@pytest.mark.parametrize("bad", [
    "```python\ndef a(x):\n    return 1\n```\nextra = 1",
    "```python\ndef a(x):\n    return 1\n```\n```\nx\n```",
    "```\n```",
])
def test_only_one_enclosing_fence_is_removed(tmp_path, bad):
    args, (a, b) = prepare(tmp_path)
    answer(tmp_path, a, bad)
    answer(tmp_path, b, "KEEP")
    with pytest.raises((ValueError, SyntaxError)):
        preview(*args)
    assert not args[-1].exists()


def test_method_at_column_zero_is_reindented(tmp_path):
    code = "class Tool:\n    def work(self, x):\n        return x\n"
    args, (job,) = prepare(tmp_path, code)
    answer(tmp_path, job, "def work(self, x):\n    return 2 * x")
    preview(*args)
    assert (args[-1] / "candidate/calc.py").read_text() == code.replace("return x", "return 2 * x")
    checks = json.loads((args[-1] / "checks.json").read_text())
    assert {"code": "method-reindented", "urn": job["urn"]} in checks["warnings"]


def test_reindent_refuses_multiline_strings(tmp_path):
    code = "class Tool:\n    def work(self, x):\n        return x\n"
    args, (job,) = prepare(tmp_path, code)
    answer(tmp_path, job, 'def work(self, x):\n    return """a\nb"""')
    with pytest.raises((ValueError, SyntaxError)):
        preview(*args)


def test_errors_name_the_failing_slice(tmp_path):
    args, (a, b) = prepare(tmp_path)
    answer(tmp_path, a, "def a(x):\n    return (")
    answer(tmp_path, b, "KEEP")
    with pytest.raises((ValueError, SyntaxError)) as err:
        preview(*args)
    assert a["urn"] in str(err.value)
