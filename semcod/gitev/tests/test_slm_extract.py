import json

import pytest

from gitev.slm import plan, preview

MODULE = ("import os\n\nLIMIT = 3\n\n\ndef _existing():\n    return 1\n\n\n"
          "def route(kind, value):\n    if kind == 'a':\n        return value + 1\n"
          "    if kind == 'b':\n        return value * 2\n    raise ValueError(kind)\n")
METHOD = "class Tool:\n    def work(self, x):\n        if x:\n            return 1\n        return 2\n"


def prepare(tmp_path, source, target, extract=True):
    (tmp_path / "calc.py").write_text(source)
    result = plan(tmp_path, tmp_path / "jobs", [(target, "Extract helpers")], extract=extract)
    (job,) = json.loads((tmp_path / "jobs/plan.json").read_text())["jobs"]
    return result["pin"], job


def attempt(tmp_path, pin, job, reply, out="probe"):
    replies = tmp_path / ("replies-" + out)
    replies.mkdir()
    (replies / (job["id"] + ".txt")).write_text(reply)
    return preview(tmp_path, tmp_path / "jobs", pin, replies, tmp_path / out)


HELPERS = ("def _route_a(value):\n    return value + 1\n\n\n"
           "def _route_b(value):\n    return value * 2\n\n\n"
           "def route(kind, value):\n    if kind == 'a':\n        return _route_a(value)\n"
           "    if kind == 'b':\n        return _route_b(value)\n    raise ValueError(kind)")


def test_extract_is_opt_in_pinned_and_changes_the_prompt(tmp_path):
    pin, job = prepare(tmp_path, MODULE, "calc.py#L10-L15")
    assert job["extract"] is True
    prompt = (tmp_path / "jobs/jobs" / job["id"] / "messages.json").read_text()
    assert "private helper functions" in prompt
    plain = tmp_path / "plain"
    plain.mkdir()
    _, other = prepare(plain, MODULE, "calc.py#L10-L15", extract=False)
    assert "extract" not in other and other["id"] != job["id"]


def test_helpers_are_inserted_before_the_function(tmp_path):
    pin, job = prepare(tmp_path, MODULE, "calc.py#L10-L15")
    result = attempt(tmp_path, pin, job, HELPERS)
    assert result["changed"] == ["calc.py"]
    namespace = {}
    exec((tmp_path / "probe/candidate/calc.py").read_text(), namespace)
    assert namespace["route"]("a", 1) == 2 and namespace["route"]("b", 3) == 6
    assert namespace["_existing"]() == 1


def test_fenced_extraction_is_normalized(tmp_path):
    pin, job = prepare(tmp_path, MODULE, "calc.py#L10-L15")
    result = attempt(tmp_path, pin, job, "```python\n" + HELPERS + "\n```")
    assert {"code": "markdown-fence-stripped", "urn": job["urn"]} in result["warnings"]


def test_method_extraction_adds_private_methods(tmp_path):
    pin, job = prepare(tmp_path, METHOD, "calc.py#L2-L5")
    reply = ("    def _truthy(self):\n        return 1\n\n"
             "    def work(self, x):\n        if x:\n            return self._truthy()\n        return 2")
    attempt(tmp_path, pin, job, reply)
    namespace = {}
    exec((tmp_path / "probe/candidate/calc.py").read_text(), namespace)
    assert namespace["Tool"]().work(1) == 1 and namespace["Tool"]._truthy


@pytest.mark.parametrize("prefix, message", [
    ("import re\n\n", "only new helper functions"),
    ("class Extra:\n    pass\n\n", "only new helper functions"),
    ("LIMIT = 4\n\n", "only new helper functions"),
    ("def public(value):\n    return value\n\n", "private and undecorated"),
    ("@staticmethod\ndef _decorated(value):\n    return value\n\n", "private and undecorated"),
    ("def __dunder(value):\n    return value\n\n", "private and undecorated"),
    ("def _existing():\n    return 2\n\n", "shadows an existing name"),
    ("def _twice():\n    return 1\n\ndef _twice():\n    return 2\n\n", "shadows an existing name"),
])
def test_only_new_private_helpers_are_accepted(tmp_path, prefix, message):
    pin, job = prepare(tmp_path, MODULE, "calc.py#L10-L15")
    with pytest.raises(ValueError, match=message):
        attempt(tmp_path, pin, job, prefix + HELPERS)


def test_target_must_come_last_and_keep_its_contract(tmp_path):
    pin, job = prepare(tmp_path, MODULE, "calc.py#L10-L15")
    with pytest.raises(ValueError, match="target function last"):
        attempt(tmp_path, pin, job, HELPERS + "\n\n\ndef _after():\n    return 0", "p1")
    with pytest.raises(ValueError, match="contract changed"):
        attempt(tmp_path, pin, job, HELPERS.replace("def route(kind, value)", "def route(kind, value=0)"), "p2")


def test_without_extract_helpers_are_still_refused(tmp_path):
    pin, job = prepare(tmp_path, MODULE, "calc.py#L10-L15", extract=False)
    with pytest.raises(ValueError, match="expected one function"):
        attempt(tmp_path, pin, job, HELPERS)
