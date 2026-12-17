"""Public CLI, native wire contract and fail-closed candidate editing."""
import io
import json
from unittest.mock import Mock, patch

import pytest

from gitev import orchestrate, stream, typed_patch
from gitev.four_state import prepare

ORIGINAL = b'kind = "flowchrt"\n'
PATCH = dict(before_sha256=typed_patch.digest(ORIGINAL), old="flowchrt", new="flowchart")


@pytest.fixture
def session(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    (a / "a.py").write_bytes(ORIGINAL)
    out = tmp_path / "session"
    prepare(a, b, out)
    return out, out / "candidate/source/a.py"


def report(regression=True):
    def changes(failing):
        return {"diff": {"changes": [
            {"sensor": "unit", "before": "pass", "after": "fail" if failing else "pass",
             "classification": "regression" if failing else "stable",
             "diagnostic": "x" * 3000 + "FAIL" if failing else "private control"},
        ]}}
    return {"source": changes(regression), "target": changes(False)}


def test_native_schema_and_limited_evidence(session, monkeypatch):
    monkeypatch.setenv("OQLLM_API_KEY", "test-key")
    monkeypatch.delenv("OQLLM_URL", raising=False)
    out, candidate = session
    frame = {"model": "qwen3.5:4b", "choices": [{"message": {"content": json.dumps(PATCH)},
                                              "finish_reason": "stop"}]}
    with patch("gitev.stream.urllib.request.build_opener") as build:
        opener = build.return_value
        opener.open.return_value = io.BytesIO(json.dumps(frame).encode())
        result = typed_patch.run(out, "source", "a.py", "mock", word_only=True,
                                 probe=lambda *_: report())
    request = json.loads(opener.open.call_args.args[0].data)
    schema = request["response_format"]["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["before_sha256"]["enum"] == [PATCH["before_sha256"]]
    assert "enum" not in stream.PATCH_SCHEMA["properties"]["before_sha256"]
    prompt = request["messages"][0]["content"]
    assert "FAIL" in prompt and "private control" not in prompt and "x" * 1601 not in prompt
    assert result == {"status": "proposal_only", "patch": PATCH, "publication_authorized": False}
    assert candidate.read_bytes() == ORIGINAL


@pytest.mark.parametrize("reply,reason", [
    ("", "empty_response"), ("{private", "invalid_json"),
    (json.dumps(PATCH | {"before_sha256": "wrong"}), "invalid_patch"),
    (json.dumps(PATCH | {"old": "flow"}), "word_scope_exceeded"),
    (json.dumps(PATCH | {"new": "two words"}), "word_scope_exceeded"),
    (json.dumps(PATCH | {"new": "x" * 65}), "word_scope_exceeded"),
    (json.dumps(PATCH | {"old": '"flowchrt"', "new": '"flowchart"'}), "word_scope_exceeded"),
    (json.dumps(PATCH | {"new": "("}), "word_scope_exceeded"),
])
def test_bad_proposals_never_write_or_reprobe(session, reply, reason):
    out, candidate = session
    probe = Mock(return_value=report())
    result = typed_patch.run(out, "source", "a.py", "mock", apply=True, word_only=True,
                             probe=probe, generator=lambda *a, **k: {"content": reply})
    assert result == {"status": "proposal_rejected", "reason": reason, "publication_authorized": False}
    probe.assert_called_once()
    assert candidate.read_bytes() == ORIGINAL
    assert "private" not in (out / "events.jsonl").read_text()


@pytest.mark.parametrize("ending", ["length", "unknown", "eof", "partial"])
def test_stream_must_finish_even_if_patch_parses(session, ending, monkeypatch):
    monkeypatch.setenv("OQLLM_API_KEY", "test-key")
    monkeypatch.delenv("OQLLM_URL", raising=False)
    out, candidate = session
    if ending in ("eof", "partial"):
        data = json.dumps({"model": "qwen3.5:4b", "choices": [{"message": {"content": json.dumps(PATCH)}}]}).encode()
        if ending == "partial":
            data += b'{"private"'
    else:
        frame = {"model": "qwen3.5:4b", "choices": [{"message": {"content": json.dumps(PATCH)},
                                                  "finish_reason": ending}]}
        data = json.dumps(frame).encode()
    with patch("gitev.stream.urllib.request.build_opener") as build:
        build.return_value.open.return_value = io.BytesIO(data)
        result = typed_patch.run(out, "source", "a.py", "mock", apply=True,
                                 probe=lambda *_: report())
    assert result["reason"] == "incomplete_generation"
    assert candidate.read_bytes() == ORIGINAL
    log = (out / "events.jsonl").read_text()
    assert "PATCH_PROPOSED" not in log and "private" not in log


def test_vanishing_control_blocks_and_rolls_back(session):
    out, candidate = session
    incomplete = report(False)
    incomplete["target"]["diff"]["changes"] = []
    gen = Mock(return_value={"content": json.dumps(PATCH)})
    for before, status in [(incomplete, "blocked_no_eligible_regression"), (report(), "repair_reverted")]:
        result = typed_patch.run(out, "source", "a.py", "mock", apply=True,
                                 probe=Mock(side_effect=[before, incomplete]), generator=gen)
        assert result["status"] == status
        assert candidate.read_bytes() == ORIGINAL
    gen.assert_called_once()


def test_rejection_stops_orchestration_and_never_grants_publication(session):
    out, _ = session
    probe = Mock(side_effect=[report()])
    propose = Mock(return_value={"status": "proposal_rejected", "reason": "invalid_json"})
    result = orchestrate.run(out, "source", "a.py", "mock", "reg", "root",
                             word_only=True, apply=True, model="qwen3.5:4b", probe=probe,
                             decide=lambda *a, **k: {"status": "advisory", "strategy": "qwen3.5:4b"},
                             patch=propose)
    assert propose.call_args.kwargs["word_only"] is True
    assert result["attempts"][0]["reason"] == "invalid_json"
    assert result["status"] == "proposal_rejected" and not result["publication_authorized"]
    with pytest.raises(ValueError, match="word-only"):
        orchestrate.run(out, "source", "a.py", "mock", "reg", "root",
                        word_only=True, old="a", new="b", apply=True, probe=probe)
    probe.assert_called_once()


@pytest.mark.parametrize("module", [orchestrate, typed_patch])
def test_rejected_cli_exits_nonzero(module, capsys):
    argv = ["--out", ".", "--side", "source", "--file", "a.py", "--image", "img", "--word-only"]
    if module is orchestrate:
        argv.extend(["--registry", "reg", "--root", "root"])
    with patch.object(module, "run", return_value={"status": "proposal_rejected"}) as invoke:
        assert module.main(argv) == 2
        assert invoke.call_args.kwargs["word_only"]
        assert json.loads(capsys.readouterr().out)["status"] == "proposal_rejected"


def test_partial_stream_timeout_is_a_rejection(session, monkeypatch):
    monkeypatch.setenv("OQLLM_API_KEY", "test-key")
    monkeypatch.delenv("OQLLM_URL", raising=False)
    out, candidate = session
    response = Mock()
    response.read.side_effect = TimeoutError("private detail")
    with patch("gitev.stream.urllib.request.build_opener") as build:
        build.return_value.open.return_value.__enter__.return_value = response
        result = typed_patch.run(out, "source", "a.py", "mock", apply=True,
                                 probe=lambda *_: report())
    assert result["reason"] == "incomplete_generation"
    assert candidate.read_bytes() == ORIGINAL
    assert "private detail" not in (out / "events.jsonl").read_text()


def test_overlapping_matches_are_ambiguous():
    raw = b'x = "aaa"\n'
    patch_data = dict(before_sha256=typed_patch.digest(raw), old="aa", new="b")
    with pytest.raises(ValueError, match="unique"):
        typed_patch.validate(json.dumps(patch_data), raw)


def test_drift_is_still_an_error_when_model_answer_is_invalid(session):
    out, candidate = session

    def change(*args, **kwargs):
        candidate.write_text("changed = True\n")
        return {"content": "{"}

    with pytest.raises(RuntimeError, match="workspace drift"):
        typed_patch.run(out, "source", "a.py", "mock", probe=lambda *_: report(), generator=change)
    assert candidate.read_text() == "changed = True\n"
