import hashlib
import io
import json

import pytest

from gitev.slm import plan, preview, run

LOGIC = "def a(x):\n    return x + 1\n\ndef b(x):\n    return x * 2\n"


class Endpoint:
    """Fake Ollama: records requests and answers from a queue."""

    def __init__(self, answers, model="qwen3.5:4b", digest="sha256:abc", models=None):
        self.answers, self.model, self.digest, self.requests = list(answers), model, digest, []
        self.models = models or [model]

    def open(self, request, timeout):
        url = request.full_url
        if url.endswith("/api/tags"):
            body = {"models": [{"name": m, "digest": self.digest + m} for m in self.models]}
        else:
            sent = json.loads(request.data)
            self.requests.append(sent)
            self.model = sent["model"]
            text, stop = self.answers.pop(0)
            if isinstance(text, Exception):
                raise text
            half = len(text) // 2
            chunks = [{"model": self.model, "done": False, "message": {"content": text[:half]}},
                      {"model": self.model, "done": False, "message": {"content": text[half:]}},
                      {"model": self.model, "done": True, "done_reason": stop, "message": {"content": ""},
                       "prompt_eval_count": 10, "eval_count": 5}]
            return io.BytesIO(b"".join(json.dumps(c).encode() + b"\n" for c in chunks))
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
    assert receipt["model_digest"] == "sha256:abcqwen3.5:4b" and receipt["options"]["seed"] == 42
    assert [j["status"] for j in receipt["jobs"]] == ["written", "incomplete"]
    assert (tmp_path / "replies" / f"{a['id']}.txt").read_text() == "def a(x):\n    return 1 + x"
    assert not (tmp_path / "replies" / f"{b['id']}.txt").exists()
    assert receipt["jobs"][0]["answer_sha256"] == hashlib.sha256(b"def a(x):\n    return 1 + x").hexdigest()
    sent = endpoint.requests[0]
    assert sent["think"] is False and sent["stream"] is True and sent["messages"][0]["role"] == "system"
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
                                              "message": {"content": "y"}}).encode() + b"\n")
            return super().open(request, timeout)

    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", opener=Liar([]))


def test_endpoint_error_is_recorded_and_other_jobs_continue(tmp_path):
    import urllib.error
    pin, (a, b) = prepare(tmp_path)
    failure = urllib.error.HTTPError("http://127.0.0.1:11434/api/chat", 502, "Bad Gateway", {}, None)
    endpoint = Endpoint([(failure, None), ("def b(x):\n    return x + x", "stop")])
    receipt = run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", opener=endpoint)
    assert [j["status"] for j in receipt["jobs"]] == ["error", "written"]
    assert "502" in receipt["jobs"][0]["error"] and receipt["jobs"][0]["urn"] == a["urn"]
    assert not (tmp_path / "replies" / f"{a['id']}.txt").exists()


def test_stream_without_final_chunk_or_with_error_is_not_written(tmp_path):
    pin, (a, _) = prepare(tmp_path)

    class Broken(Endpoint):
        def open(self, request, timeout):
            if request.full_url.endswith("/api/chat"):
                body = self.answers.pop(0)
                return io.BytesIO(body)
            return super().open(request, timeout)

    partial = json.dumps({"model": "qwen3.5:4b", "done": False, "message": {"content": "def a("}}).encode() + b"\n"
    error = json.dumps({"error": "out of memory"}).encode() + b"\n"
    receipt = run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", opener=Broken([partial, error]))
    assert [j["status"] for j in receipt["jobs"]] == ["error", "error"]
    assert "final chunk" in receipt["jobs"][0]["error"] and "out of memory" in receipt["jobs"][1]["error"]
    assert not list((tmp_path / "replies").glob("*.txt"))


def test_invalid_reply_escalates_to_the_next_model(tmp_path):
    pin, (a, b) = prepare(tmp_path)
    endpoint = Endpoint([("```python\ndef a(x):\n    return 1 + x\n```", "stop"),
                         ("import os\ndef b(x): pass", "stop"),
                         ("def b(x):\n    return x + x", "stop")],
                        models=["qwen3.5:4b", "qwen3:8b"])
    receipt = run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", escalate=["qwen3:8b"], opener=endpoint)
    first, second = receipt["jobs"]
    assert first["status"] == "written" and first["model"] == "qwen3.5:4b"
    assert first["warnings"] == ["markdown-fence-stripped"] and len(first["attempts"]) == 1
    assert second["status"] == "written" and second["model"] == "qwen3:8b"
    assert [x["status"] for x in second["attempts"]] == ["rejected", "written"]
    assert "expected one function" in second["attempts"][0]["error"]
    assert (tmp_path / "replies/rejected" / f"{b['id']}.1.txt").read_text().startswith("import os")
    assert set(receipt["models"]) == {"qwen3.5:4b", "qwen3:8b"}
    assert [r["model"] for r in endpoint.requests] == ["qwen3.5:4b", "qwen3.5:4b", "qwen3:8b"]


def test_all_models_rejected_leaves_job_for_a_human(tmp_path):
    pin, (a, _) = prepare(tmp_path)
    endpoint = Endpoint([("def a(x):\n    return (", "stop"), ("def a(x, y):\n    return x", "stop")],
                        models=["qwen3.5:4b", "qwen3:8b"])
    receipt = run(tmp_path, tmp_path / "jobs", pin, tmp_path / "replies", only=a["urn"],
                  escalate=["qwen3:8b"], opener=endpoint)
    (job,) = receipt["jobs"]
    assert job["status"] == "rejected" and "contract changed" in job["error"]
    assert not (tmp_path / "replies" / f"{a['id']}.txt").exists()


def test_escalation_models_must_be_distinct_and_available(tmp_path):
    pin, _ = prepare(tmp_path)
    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", pin, tmp_path / "r1", escalate=["qwen3.5:4b"], opener=Endpoint([]))
    with pytest.raises(ValueError):
        run(tmp_path, tmp_path / "jobs", pin, tmp_path / "r2", escalate=["missing"], opener=Endpoint([]))
