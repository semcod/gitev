import io
import json
import urllib.error
import urllib.request

import pytest

from gitev.slm import __main__ as slm_cli
from gitev.slm import plan
from gitev.slm import planfile as adapter


@pytest.fixture(autouse=True)
def cloud_key(monkeypatch):
    monkeypatch.setenv("OQLLM_API_KEY", "test-key")
    monkeypatch.delenv("OQLLM_URL", raising=False)


class MockOpener:
    """Offline mocked OQLLM HTTP transport for gitev.slm CLI exit-code tests."""

    def __init__(self, answers, models=("qwen3.5:4b",)):
        self.answers = list(answers)
        self.models = list(models)
        self.chat_requests = []

    def open(self, request, timeout=30):
        url = request.full_url
        if url.endswith("/v1/models/"):
            body = {"data": [{"id": m, "digest": f"sha256:{m}"} for m in self.models]}
            return io.BytesIO(json.dumps(body).encode())
        sent = json.loads(request.data)
        self.chat_requests.append(sent)
        text, stop = self.answers.pop(0)
        if isinstance(text, Exception):
            raise text
        body = {
            "model": sent["model"],
            "choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": stop}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        }
        return io.BytesIO(json.dumps(body).encode())


def _setup_project(root, *, multi=False):
    root.mkdir(parents=True, exist_ok=True)
    if multi:
        logic = "def a(x):\n    return x + 1\n\ndef b(x):\n    return x * 2\n"
        tests = "from calc import a, b\n\ndef test_ab():\n    assert a(1) == 2 and b(2) == 4\n"
    else:
        logic = "def a(x):\n    return x + 1\n"
        tests = "from calc import a\n\ndef test_a():\n    assert a(1) == 2\n"
    (root / "calc.py").write_text(logic, encoding="utf-8")
    (root / "test_calc.py").write_text(tests, encoding="utf-8")
    bundle = root.parent / "bundle"
    result = plan(root, bundle, [("calc.py", "Simplify")], tests=["test_calc.py"])
    jobs = json.loads((bundle / "plan.json").read_text(encoding="utf-8"))["jobs"]
    return bundle, result["pin"], jobs


def _write_binding(tmp_path, pin, job):
    binding = tmp_path / "binding.json"
    binding.write_text(
        json.dumps(
            {
                "schema": adapter.BINDING_SCHEMA,
                "repository": "semcod/example",
                "ticket_id": "PLF-009",
                "run_id": "cli-exit-run",
                "session_id": "sess-1",
                "actor": "worker-1",
                "claim_run_id": "claim-1",
                "pin": pin,
                "slice_urn": job["urn"],
                "path": job["path"],
            }
        ),
        encoding="utf-8",
    )
    return binding


def test_direct_written_only_returns_zero_and_valid_json(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    bundle, pin, jobs = _setup_project(root, multi=True)
    opener = MockOpener([
        ("def a(x):\n    return 1 + x", "stop"),
        ("def b(x):\n    return x + x", "stop"),
    ])
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    replies = tmp_path / "replies"
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(replies), "--url", "https://api.oqllm.com",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert [j["status"] for j in out["jobs"]] == ["written", "written"]
    assert all((replies / f"{j['id']}.txt").is_file() for j in jobs)


def test_direct_http_502_error_returns_nonzero_without_retry(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    bundle, pin, jobs = _setup_project(root)
    err = urllib.error.HTTPError("https://api.oqllm.com/v1/chat/completions", 502, "Bad Gateway", {}, None)
    opener = MockOpener([(err, None)])
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(tmp_path / "replies"), "--url", "https://api.oqllm.com",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert out["jobs"][0]["status"] == "error"
    assert len(opener.chat_requests) == 1


@pytest.mark.parametrize(
    ("answer", "stop", "expected_status"),
    [
        ("def a(x):\n    return 1 +", "length", "incomplete"),
        ("def a(x):\n    return (", "stop", "rejected"),
    ],
)
def test_direct_incomplete_and_rejected_return_nonzero(tmp_path, monkeypatch, capsys, answer, stop, expected_status):
    root = tmp_path / "proj"
    bundle, pin, _ = _setup_project(root)
    opener = MockOpener([(answer, stop)])
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(tmp_path / "replies"), "--url", "https://api.oqllm.com",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert out["jobs"][0]["status"] == expected_status


def test_direct_kept_aligned_with_blocked_returns_nonzero(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    bundle, pin, (job,) = _setup_project(root)
    replies = tmp_path / "replies"
    replies.mkdir()
    (replies / f"{job['id']}.txt").write_text("def a(x):\n    return 1 + x", encoding="utf-8")
    opener = MockOpener([])
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(replies), "--url", "https://api.oqllm.com",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert out["jobs"][0]["status"] == "kept"
    assert opener.chat_requests == []


@pytest.mark.parametrize(
    ("second_answer", "second_stop", "expected_second"),
    [
        (urllib.error.HTTPError("https://api.oqllm.com/v1/chat/completions", 502, "Bad Gateway", {}, None), None, "error"),
        ("def b(x):\n    return x +", "length", "incomplete"),
        ("def b(x):\n    return (", "stop", "rejected"),
    ],
)
def test_direct_mixed_batches_return_nonzero(tmp_path, monkeypatch, capsys, second_answer, second_stop, expected_second):
    root = tmp_path / "proj"
    bundle, pin, _ = _setup_project(root, multi=True)
    opener = MockOpener([("def a(x):\n    return 1 + x", "stop"), (second_answer, second_stop)])
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(tmp_path / "replies"), "--url", "https://api.oqllm.com",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert [j["status"] for j in out["jobs"]] == ["written", expected_second]


def test_direct_mixed_written_and_kept_returns_nonzero(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    bundle, pin, (job_a, _) = _setup_project(root, multi=True)
    replies = tmp_path / "replies"
    replies.mkdir()
    (replies / f"{job_a['id']}.txt").write_text("def a(x):\n    return 1 + x", encoding="utf-8")
    opener = MockOpener([("def b(x):\n    return x + x", "stop")])
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(replies), "--url", "https://api.oqllm.com",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert [j["status"] for j in out["jobs"]] == ["kept", "written"]


@pytest.mark.parametrize("fake_result", [{"jobs": [{"status": "mystery"}]}, {"jobs": []}, {}])
def test_unknown_or_empty_jobs_returns_nonzero(tmp_path, monkeypatch, capsys, fake_result):
    root = tmp_path / "proj"
    bundle, pin, _ = _setup_project(root)
    monkeypatch.setattr(slm_cli, "run", lambda *a, **kw: fake_result)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(tmp_path / "replies"),
    ])
    assert json.loads(capsys.readouterr().out) == fake_result
    assert rc == 1


def test_transient_error_then_escalation_written_returns_zero(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    bundle, pin, _ = _setup_project(root)
    err = urllib.error.HTTPError("https://api.oqllm.com/v1/chat/completions", 502, "Bad Gateway", {}, None)
    opener = MockOpener(
        [(err, None), ("def a(x):\n    return 1 + x", "stop")],
        models=("qwen3.5:4b", "deepseek/deepseek-v4.1-flash-1214"),
    )
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(tmp_path / "replies"),
        "--url", "https://api.oqllm.com",
        "--model", "qwen3.5:4b", "--escalate", "deepseek/deepseek-v4.1-flash-1214",
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["jobs"][0]["status"] == "written"
    assert [a["status"] for a in out["jobs"][0]["attempts"]] == ["error", "written"]


@pytest.mark.parametrize(
    ("mode", "expected_rc", "expected_outcome"),
    [
        ("written", 0, "succeeded"),
        ("kept", 1, "blocked"),
        ("error", 1, "failed"),
        ("incomplete", 1, "failed"),
        ("rejected", 1, "failed"),
    ],
)
def test_planfile_bound_modes_align_exit_code_with_finished_event(
    tmp_path, monkeypatch, capsys, mode, expected_rc, expected_outcome
):
    root = tmp_path / "proj"
    bundle, pin, (job,) = _setup_project(root)
    binding = _write_binding(tmp_path, pin, job)
    events = tmp_path / "events.jsonl"
    replies = tmp_path / "replies"
    answers = []
    if mode == "written":
        answers = [("def a(x):\n    return 1 + x", "stop")]
    elif mode == "kept":
        replies.mkdir()
        (replies / f"{job['id']}.txt").write_text("def a(x):\n    return 1 + x", encoding="utf-8")
    elif mode == "error":
        err = urllib.error.HTTPError("https://api.oqllm.com/v1/chat/completions", 502, "Bad Gateway", {}, None)
        answers = [(err, None)]
    elif mode == "incomplete":
        answers = [("def a(x):\n    return 1 +", "length")]
    elif mode == "rejected":
        answers = [("def a(x):\n    return (", "stop")]

    opener = MockOpener(answers)
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: opener)
    rc = slm_cli.main([
        "run", "--root", str(root), "--bundle", str(bundle),
        "--pin", pin, "--replies", str(replies), "--url", "https://api.oqllm.com",
        "--planfile-binding", str(binding), "--planfile-events", str(events),
    ])
    out = json.loads(capsys.readouterr().out)
    assert rc == expected_rc
    assert out["jobs"][0]["status"] == mode
    records = [json.loads(line) for line in events.read_text(encoding="utf-8").splitlines()]
    assert records[-1]["event"]["kind"] == "finished"
    assert records[-1]["event"]["outcome"] == expected_outcome


def test_invalid_arguments_and_unaffected_compare(tmp_path, monkeypatch, capsys):
    root = tmp_path / "proj"
    bundle, pin, (job,) = _setup_project(root)
    binding = _write_binding(tmp_path, pin, job)
    with pytest.raises(SystemExit) as exc:
        slm_cli.main([
            "run", "--root", str(root), "--bundle", str(bundle),
            "--pin", pin, "--replies", str(tmp_path / "replies"),
            "--planfile-binding", str(binding),
        ])
    assert exc.value.code == 2

    cases = tmp_path / "cases.json"
    cases.write_text('[{"id": "c1", "args": [1]}]', encoding="utf-8")
    monkeypatch.setattr(slm_cli, "compare", lambda *a, **kw: {"observed_match": True})
    assert slm_cli.main([
        "compare", "--baseline", str(root), "--candidate", str(root),
        "--function", "calc:a", "--cases", str(cases), "--image", "py@sha256:" + "0" * 64,
    ]) == 0
    assert json.loads(capsys.readouterr().out) == {"observed_match": True, "function": "calc:a"}

    monkeypatch.setattr(slm_cli, "compare", lambda *a, **kw: {"observed_match": False})
    assert slm_cli.main([
        "compare", "--baseline", str(root), "--candidate", str(root),
        "--function", "calc:a", "--cases", str(cases), "--image", "py@sha256:" + "0" * 64,
    ]) == 1
