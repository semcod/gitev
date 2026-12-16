from gitev.slm import plan
from gitev.slm.focus import callers, focus, index_tests

MODULE = b"""def build(spec):
    _services(spec)
    return _wrap(spec)

def _wrap(spec):
    return _inner(spec)

def _inner(spec):
    return spec

def _services(spec):
    return spec

class Bridge:
    def from_text(self, text):
        return self._spec(text)

    def _spec(self, text):
        return text
"""
TESTS = {"test_build.py": b"from mod import build, Bridge\n\ndef test_build():\n    assert build(1) == 1\n\n"
                          b"def test_bridge():\n    assert Bridge().from_text('x') == 'x'\n"}


def job(symbol):
    return {"symbol": symbol, "path": "mod.py", "first": 1, "last": 1}


def test_callers_follow_same_module_chain():
    assert callers(MODULE, "_inner") == {"_wrap", "build"}
    assert callers(MODULE, "_inner", depth=1) == {"_wrap"}
    assert callers(MODULE, "_spec") == {"from_text"}


def test_private_target_uses_public_callers_and_says_so():
    index, _ = index_tests(TESTS)
    found = focus(job("_inner"), index, {}, MODULE)
    assert found["unit"] == ["test_build.py::test_build"] and found["via"] == ["build"]
    method = focus(job("Bridge._spec"), index, {}, MODULE)
    assert method["unit"] == ["test_build.py::test_bridge"] and method["via"] == ["from_text"]


def test_direct_hits_and_public_targets_do_not_fall_back():
    index, _ = index_tests({"test_direct.py": b"from mod import _inner\n\ndef test_inner():\n    assert _inner(2) == 2\n",
                            **TESTS})
    assert "via" not in focus(job("_inner"), index, {}, MODULE)
    assert "via" not in focus(job("build"), index, {}, MODULE)
    assert focus(job("_services"), index, {}, None) == {"unit": [], "e2e": [], "coverage_hits": []}


def test_plan_records_indirect_selection(tmp_path):
    (tmp_path / "mod.py").write_bytes(MODULE)
    (tmp_path / "test_build.py").write_bytes(TESTS["test_build.py"])
    plan(tmp_path, tmp_path / "out", [("mod.py#L11-L12", "Keep")], tests=["test_build.py"])
    import json
    (found,) = json.loads((tmp_path / "out/plan.json").read_text())["jobs"]
    assert found["symbol"] == "_services" and found["tests"]["via"] == ["build"]
    assert found["tests"]["unit"] == ["test_build.py::test_build"]
