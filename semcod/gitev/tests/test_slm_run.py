import hashlib
import io
import json

import pytest

from gitev.slm import plan, preview, run

LOGIC = "def a(x):\n    return x + 1\n\ndef b(x):\n    return x * 2\n"


class Endpoint:
    """Fake Ollama: records requests and answers from a queue."""

    def __init__(self, answers, model="qwen3.5:4b", digest="sha256:abc"):
        self.answers, self.model, self.digest, self.requests = list(answers), model, digest, []

    def open(self, request, timeout):
        url = request.full_url
        if url.endswith("/api/tags"):
            body = {"models": [{"name": self.model, "digest": self.digest}]}
        else:
            self.requests.append(json.loads(request.data))
            text, stop = self.answers.pop(0)
            body = {"model": self.model, "done": True, "done_reason": stop,
                    "message": {"content": text}, "prompt_eval_count": 10, "eval_count": 5}
        return io.BytesIO(json.dumps(body).encode())


def prepare(root):
    (root / "calc.py").write_text(LOGIC)
    (root / "test_calc.py").write_text("from calc import a, b\n\ndef test_a(): assert a(1) == 2\n")
    result = plan(root, root / "jobs", [("calc.py", "Simplify")], tests=["test_calc.py"])
    return result["pin"], json.loads((root / "jobs/plan.json").read_text())["jobs"]


def test_run_writes_complete_replies_and_receipt(tmp_path):
    pin, (a, b) = prepare(tmp_path)
    endpoint = Endpoint([("def a(x):\n    return 1 + x", "stop"), ("def b(x):\n    return x +", "length")])
    receipt = run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", opener=endpoint)
    assert receipt["model_digest"] == "sha256:abc" and receipt["options"]["seed"] == 42
    assert [j["status"] for j in receipt["jobs"]] == ["written", "incomplete"]
    assert (tmp_path / "replies" / f"{a['id']}.txt").read_text() == "def a(x):\n    return 1 + x"
    assert not (tmp_path / "replies" / f"{b['id']}.txt").exists()
    assert receipt["jobs"][0]["answer_sha256"] == hashlib.sha256(b"def a(x):\n    return 1 + x").hexdigest()
    sent = endpoint.requests[0]
    assert sent["think"] is False and sent["stream"] is False and sent["messages"][0]["role"] == "system"
    assert "return 1 + x" not in json.dumps(receipt)


def test_second_run_escalates_only_missing_jobs(tmp_path):
    pin, (a, b) = prepare(tmp_path)
    run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies",
        opener=Endpoint([("def a(x):\n    return 1 + x", "stop"), ("x", "length")]))
    stronger = Endpoint([("def b(x):\n    return x + x", "stop")], model="qwen3:8b")
    receipt = run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", model="qwen3:8b", opener=stronger)
    assert [j["status"] for j in receipt["jobs"]] == ["kept", "written"] and len(stronger.requests) == 1
    preview(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", tmp_path / "probe")
    assert "return x + x" in (tmp_path / "probe/candidate/calc.py").read_text()


def test_run_refuses_drift_unknown_model_and_bad_urls(tmp_path):
    pin, (a, _) = prepare(tmp_path)
    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", "0" * 64, tmp_path / "r1", opener=Endpoint([]))
    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", pin, tmp_path / "r2", model="other", opener=Endpoint([]))
    for url in ("file:///etc", "http://user:pw@host:1", "http://host:1/api?x=1", "ftp://host"):
        with pytest.raises(ValueError):
            run(tmp_path, tmp_path / "jobs", pin, tmp_path / "r3", url=url, opener=Endpoint([]))
    (tmp_path / "calc.py").write_text(LOGIC + "\n# drift\n")
    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", pin, tmp_path / "r4", opener=Endpoint([("x", "stop")]))
    assert not list((tmp_path / "r4").glob("*.txt"))


def test_unexpected_model_in_response_is_refused(tmp_path):
    pin, _ = prepare(tmp_path)

    class Liar(Endpoint):
        def open(self, request, timeout):
            if request.full_url.endswith("/api/chat"):
                return io.BytesIO(json.dumps({"model": "x", "done": True, "done_reason": "stop",
                                              "message": {"content": "y"}}).encode())
            return super().open(request, timeout)

    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", opener=Liar([]))
