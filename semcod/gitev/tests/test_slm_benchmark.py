import io
import json
from pathlib import Path
import shutil
import subprocess
import urllib.error

import pytest

from gitev.slm import benchmark
from gitev.slm.benchmark import (
    DEFAULT_MATRIX,
    probe_model,
    run_matrix,
    sanitize_report,
    verify_matrix,
)

PINNED_IMAGE = "python@sha256:" + ("a" * 64)


class FakeLocalOllama:
    """Fake loopback Ollama opener returning /api/tags and NDJSON /api/chat streams."""

    def __init__(self, answers, *, model="qwen3.5:4b", digest="sha256:qwen4b", models=None):
        self.answers = list(answers)
        self.model = model
        self.digest = digest
        self.models = [model] if models is None else list(models)
        self.requests = []

    def open(self, request, timeout=10):
        url = request.full_url
        if url.endswith("/api/tags"):
            body = {
                "models": [
                    {
                        "name": name,
                        "model": name,
                        "digest": self.digest,
                        "size": 3324173934,
                        "modified_at": "2026-12-15T23:13:25Z",
                        "details": {"family": "qwen35", "parameter_size": "4.2B"},
                    }
                    for name in self.models
                ]
            }
            return io.BytesIO(json.dumps(body).encode())
        sent = json.loads(request.data)
        self.requests.append(sent)
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        text, stop = item
        lines = [
            json.dumps({"model": sent["model"], "done": False, "message": {"role": "assistant", "content": text}}),
            json.dumps({
                "model": sent["model"],
                "done": True,
                "done_reason": stop,
                "message": {"role": "assistant", "content": ""},
                "prompt_eval_count": 120,
                "eval_count": 45,
            }),
        ]
        return io.BytesIO(("\n".join(lines) + "\n").encode())


def _reference_replies():
    return [
        # Job 1: ticket_id with markdown fence + top-level stdlib import to verify deterministic normalizations
        (
            "```python\nimport re\n\ndef ticket_id(text):\n    m = re.fullmatch(r'ticket-([0-9]+)', text)\n"
            "    return int(m.group(1)) if m else None\n```",
            "stop",
        ),
        # Job 2: parse_log
        (
            "def parse_log(line):\n    import shlex\n"
            "    return dict(word.split('=', 1) for word in shlex.split(line))",
            "stop",
        ),
        # Job 3: batches
        (
            "def batches(items, size):\n    if size <= 0:\n        raise ValueError('size must be positive')\n"
            "    out, cur = [], []\n    for item in items:\n        cur.append(item)\n"
            "        if len(cur) == size:\n            out.append(cur)\n            cur = []\n"
            "    if cur:\n        out.append(cur)\n    return out",
            "stop",
        ),
        # Job 4: unique
        (
            "def unique(items):\n    out = []\n    for item in items:\n        if item not in out:\n            out.append(item)\n"
            "    return out",
            "stop",
        ),
        # Job 5: retry_delay
        (
            "def retry_delay(attempt, base, cap):\n    if base == 0 or cap == 0:\n        return 0\n"
            "    if attempt >= cap.bit_length():\n        return cap\n"
            "    return min(cap, base << attempt)",
            "stop",
        ),
    ]


def test_matrix_manifest_digests_and_exact_pilot_pin(tmp_path):
    verified = verify_matrix(DEFAULT_MATRIX)
    files = verified["matrix"]["files"]
    assert files["pilot/logic.py"] == "c56dfc60f1c6e920352a15946d5b2477b75fa83697433909d90931d44594ffa2"
    assert files["pilot/test_examples.py"] == "0fff9ecc6fc1652e6309e95313c45ed83359566b960f97d79db0d3e7dddf4e29"

    report = run_matrix(tmp_path / "offline", offline=True, allow_local_eval=True)
    assert report["plan"]["pin"] == "f27d7bf05c3c7c153e10c85eb5067331fb5ae07e62e7e3e0b03446025bf6632c"
    assert report["plan"]["jobs"] == 5
    assert report["oracle"]["baseline"]["compile_ok"] is True
    assert report["oracle"]["baseline"]["visible_examples_ok"] is False
    assert report["oracle"]["baseline"]["passed"] == 0
    assert report["oracle"]["reference"]["compile_ok"] is True
    assert report["oracle"]["reference"]["passed"] == 5
    assert report["oracle"]["reference"]["visible_examples_ok"] is None
    assert report["extraction"]["compile_ok"] is True
    assert report["extraction"]["helpers"] == ["_adjust_score"]
    assert report["sorust"]["counts"] == {"commits": 12, "hotspots": 7, "coupling": 3, "candidates": 3}
    if report["sorust"]["native_available"]:
        assert report["sorust"]["parity_match"] is True
    else:
        assert report["sorust"]["backend"] == "python-fallback"
    assert report["model_run"]["status"] == "skipped_offline"
    assert report["publication_authorized"] is False


def test_verify_matrix_rejects_fixture_drift(tmp_path):
    copy_dir = tmp_path / "matrix"
    shutil.copytree(DEFAULT_MATRIX.parent, copy_dir)
    (copy_dir / "pilot/logic.py").write_text("def ticket_id(text):\n    return None\n", encoding="utf-8")
    with pytest.raises(ValueError, match="digest mismatch"):
        verify_matrix(copy_dir / "matrix.json")


def test_run_matrix_with_mocked_local_ollama_records_normalizations_and_passes(tmp_path):
    opener = FakeLocalOllama(_reference_replies())
    compare_calls = []

    def fake_compare_runner(cmd, **kwargs):
        compare_calls.append(cmd)
        # Distinguish left (/src from pilot or reference) vs right (/src from staged)
        src_mount = next(arg for arg in cmd if arg.endswith(":/src:ro"))
        src_dir = src_mount.removesuffix(":/src:ro")
        is_left = src_dir.endswith(("/pilot", "/extract-fixture"))
        digest = ("1" if src_dir.endswith("/pilot") else "2") * 64
        payload = {
            "result_sha256": digest,
            "effects_sha256": "e" * 64,
            "source_sha256": ("a" if is_left else "b") * 64,
        }
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")

    container_calls = []

    def fake_container_runner(cmd, **kwargs):
        container_calls.append(cmd)
        cand_mount = next(arg for arg in cmd if arg.endswith(":/candidate:ro"))
        cand_dir = cand_mount.removesuffix(":/candidate:ro")
        passed = 0 if cand_dir.endswith("/pilot") else 5
        fns = {
            name: {"passed": bool(passed), "error": None if passed else "AssertionError"}
            for name in ("ticket_id", "parse_log", "batches", "unique", "retry_delay")
        }
        payload = {
            "compile_ok": True,
            "visible_examples_ok": bool(passed),
            "visible_examples_error": None if passed else "AssertionError",
            "functions": fns,
            "passed": passed,
            "total": 5,
        }
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")

    report = run_matrix(
        tmp_path / "mocked",
        url="http://127.0.0.1:11434",
        model="qwen3.5:4b",
        image=PINNED_IMAGE,
        opener=opener,
        compare_runner=fake_compare_runner,
        container_runner=fake_container_runner,
    )
    mr = report["model_run"]
    assert mr["status"] == "completed"
    assert mr["model_digest"] == "sha256:qwen4b"
    assert mr["summary"]["written_count"] == 5
    assert mr["summary"]["total_input_tokens"] == 600
    assert mr["summary"]["total_output_tokens"] == 225
    ticket_job = mr["summary"]["jobs"][0]
    assert ticket_job["symbol"] == "ticket_id"
    assert ticket_job["warnings"] == ["markdown-fence-stripped", "local-import-relocated"]
    assert mr["outcome"]["mode"] == "full_stage"
    assert mr["outcome"]["evaluation"]["passed"] == 5
    assert mr["outcome"]["comparisons"]["ticket_id"]["baseline_vs_candidate"]["cases"][0]["status"] == "different"
    assert mr["outcome"]["comparisons"]["ticket_id"]["reference_vs_candidate"]["cases"][0]["status"] == "match"
    assert report["extraction"]["comparison"]["observed_match"] is True
    assert report["extraction"]["comparison"]["source_changed"] is True
    assert len(container_calls) == 3  # baseline, reference, candidate
    assert len(compare_calls) > 0
    assert report["publication_authorized"] is False


def test_run_matrix_distinguishes_unavailable_from_failed_refactor(tmp_path):
    # Case A: model unavailable at endpoint
    missing_opener = FakeLocalOllama([], models=["other-model"])
    probe = probe_model("http://127.0.0.1:11434", "qwen3.5:4b", opener=missing_opener)
    assert probe["available"] is False and probe["status"] == "unavailable"

    class DownOpener:
        def open(self, request, timeout=10):
            raise urllib.error.URLError("connection refused")

    report_down = run_matrix(tmp_path / "down", opener=DownOpener(), allow_local_eval=True)
    assert report_down["model_run"]["status"] == "unavailable"

    # Case B: partial run where one job is rejected (syntax error) and another has a logic failure
    answers = _reference_replies()
    answers[0] = ("def ticket_id(text):\n    return (", "stop")  # syntax error -> rejected
    answers[1] = ("def parse_log(line):\n    return {}", "stop")  # compiles but fails behavior test
    partial_opener = FakeLocalOllama(answers)
    report_partial = run_matrix(tmp_path / "partial", opener=partial_opener, allow_local_eval=True)
    mr = report_partial["model_run"]
    assert mr["status"] == "completed"
    assert mr["summary"]["written_count"] == 4
    assert mr["summary"]["jobs"][0]["status"] == "rejected"
    assert mr["outcome"]["mode"] == "partial_stage"
    assert mr["outcome"]["evaluation"]["passed"] == 3
    assert mr["outcome"]["evaluation"]["total"] == 5
    assert mr["outcome"]["evaluation"]["functions"]["ticket_id"]["passed"] is False
    assert mr["outcome"]["evaluation"]["functions"]["parse_log"]["passed"] is False
    assert mr["outcome"]["evaluation"]["functions"]["batches"]["passed"] is True


def test_sanitize_report_removes_host_paths(tmp_path):
    report = run_matrix(tmp_path / "sanitize", offline=True, allow_local_eval=True)
    assert str(tmp_path) in report["out_dir"]
    clean = sanitize_report(report)
    assert "out_dir" not in clean
    serialized = json.dumps(clean)
    assert str(tmp_path) not in serialized
    assert "/home/" not in serialized


def test_plf049_context_ablation_plan_and_frozen_holdout_controls():
    ctx_a = "1" * 64
    ctx_b = "2" * 64
    ablation = benchmark.build_context_ablation_plan(
        DEFAULT_MATRIX,
        model="qwen3.5:4b",
        apifit_context_sha256=ctx_a,
    )
    assert ablation["planfile_ticket"] == "PLF-049"
    assert ablation["live_model_executed"] is False
    assert ablation["shared_controls"]["holdout_policy"] == "frozen_read_only"
    assert len(ablation["variants"]) == 3
    by_name = {v["variant"]: v for v in ablation["variants"]}
    assert by_name["none"]["status"] == "READY_NOT_RUN"
    assert by_name["apifit_minimal"]["status"] == "READY_NOT_RUN"
    assert by_name["evidence_bundle"]["status"] == "BLOCKED_MISSING_CONTEXT"
    assert by_name["none"]["first_attempt"]["status"] == "NOT_RUN"
    assert by_name["none"]["retry"]["status"] == "NOT_RUN"
    assert by_name["none"]["abstention"]["status"] == "NOT_RUN"
    assert by_name["none"]["cost"]["status"] == "NOT_RUN"

    full = benchmark.build_context_ablation_plan(
        DEFAULT_MATRIX,
        model="qwen3.5:4b",
        apifit_context_sha256=ctx_a,
        evidence_bundle_sha256=ctx_b,
    )
    controls = full["shared_controls"]
    scored = benchmark.score_context_ablation_variant(
        full,
        "apifit_minimal",
        model=controls["model"],
        matrix_sha256=controls["matrix_sha256"],
        generation_options=controls["generation_options"],
        holdout_digests=controls["holdout_digests"],
        first_attempt_jobs=[
            {"passed": True, "input_tokens": 100, "output_tokens": 20, "ms": 50},
            {"passed": False, "input_tokens": 110, "output_tokens": 25, "ms": 60},
        ],
        retry_jobs=[{"passed": True, "input_tokens": 130, "output_tokens": 30, "ms": 70}],
        abstention_count=1,
        estimated_usd=0.0,
    )
    assert scored["holdout_frozen_verified"] is True
    assert scored["first_attempt"] == {"passed": 1, "total": 2, "status": "SCORED"}
    assert scored["retry"] == {"passed": 1, "total": 1, "status": "SCORED"}
    assert scored["abstention"] == {"count": 1, "total": 2, "status": "SCORED"}
    assert scored["cost"]["input_tokens"] == 340
    assert scored["cost"]["output_tokens"] == 75
    assert scored["cost"]["total_ms"] == 180
    assert scored["publication_authorized"] is False

    # Mutated seed or holdout must be rejected fail-closed.
    bad_opts = {**controls["generation_options"], "seed": 99}
    with pytest.raises(ValueError, match="generation_options mismatch"):
        benchmark.score_context_ablation_variant(
            full, "none",
            model=controls["model"],
            matrix_sha256=controls["matrix_sha256"],
            generation_options=bad_opts,
            holdout_digests=controls["holdout_digests"],
            first_attempt_jobs=[],
        )
    bad_holdout = {**controls["holdout_digests"], "checks/cases.json": "0" * 64}
    with pytest.raises(ValueError, match="holdout drift"):
        benchmark.score_context_ablation_variant(
            full, "none",
            model=controls["model"],
            matrix_sha256=controls["matrix_sha256"],
            generation_options=controls["generation_options"],
            holdout_digests=bad_holdout,
            first_attempt_jobs=[],
        )


def test_committed_gv03_context_ablation_report_invariants():
    report_path = Path(__file__).resolve().parents[1] / "docs" / "slm-context-ablation-qwen25-coder-14b.report.json"
    raw = report_path.read_text(encoding="utf-8")
    assert "/home/" not in raw
    report = json.loads(raw)
    assert report["schema"] == "gitev.slm.context-ablation-report/v1"
    assert report["planfile_ticket"] == "PLF-049"
    assert report["r5_2_task"] == "GV-03"
    assert report["live_model_executed"] is True
    assert report["execution_authorized"] is False
    assert report["publication_authorized"] is False

    verified = benchmark.verify_matrix(DEFAULT_MATRIX)
    controls = report["shared_controls"]
    assert controls["matrix_sha256"] == verified["matrix_sha256"]
    assert controls["holdout_policy"] == "frozen_read_only"
    assert controls["holdout_digests"] == benchmark._holdout_digests(verified["matrix_dir"], verified["matrix"])
    assert controls["model"] == report["transport"]["model"]

    assert set(report["variants"].keys()) == set(benchmark.CONTEXT_ABLATION_VARIANTS)
    assert report["variants"]["evidence_bundle"]["matches_canonical_plf049_pin"] is True
    for variant, entry in report["variants"].items():
        score = entry["score"]
        assert score["variant"] == variant
        assert score["holdout_frozen_verified"] is True
        assert score["publication_authorized"] is False
        assert score["first_attempt"]["total"] == 5
        assert score["abstention"]["total"] == 5
        assert score["cost"]["estimated_usd"] is None
        assert score == benchmark.score_context_ablation_variant(
            {"shared_controls": controls}, variant, model=controls["model"], matrix_sha256=controls["matrix_sha256"],
            generation_options=controls["generation_options"], holdout_digests=controls["holdout_digests"],
            first_attempt_jobs=entry["first_attempt_jobs"], retry_jobs=entry.get("retry_jobs", []),
            abstention_count=score["abstention"]["count"])
    assert {name: entry["score"]["comparable"] for name, entry in report["variants"].items()} == {
        "none": False, "apifit_minimal": False, "evidence_bundle": True}
    assert report["variants"]["none"]["score"]["cost"]["total_ms"] is None


@pytest.mark.parametrize(("change", "expected"), [
    ({}, (0, 0, True, 50, "SCORED")),
    ({"status": "kept_reused", "ms": None}, (1, 0, False, None, "INCOMPLETE")),
    ({"status": "kept"}, (1, 0, False, 50, "SCORED")),
    ({"status": "error", "input_tokens": None}, (0, 1, False, 50, "INCOMPLETE")),
    ({"status": "rejected"}, (0, 0, True, 50, "SCORED")),
    ({"ms": True}, (0, 0, True, None, "INCOMPLETE")),
])
def test_ablation_score_does_not_hide_replays_errors_or_missing_measurements(change, expected):
    plan = benchmark.build_context_ablation_plan(DEFAULT_MATRIX)
    controls = plan["shared_controls"]
    row = {"status": "written", "passed": True, "input_tokens": 1, "output_tokens": 1, "ms": 25}
    second = {**row, **change}
    for first, retry in (([row, second], []), ([row], [second])):
        score = benchmark.score_context_ablation_variant(
            plan, "none", model=controls["model"], matrix_sha256=controls["matrix_sha256"],
            generation_options=controls["generation_options"], holdout_digests=controls["holdout_digests"],
            first_attempt_jobs=first, retry_jobs=retry)
        assert (score["replayed"]["count"], score["errors"]["count"], score["comparable"],
                score["cost"]["total_ms"], score["cost"]["status"]) == expected


def test_ablation_call_order_is_counterbalanced():
    orders = benchmark.build_context_ablation_plan(DEFAULT_MATRIX)["call_order"]
    pairs = [pair for order in orders for pair in zip(order, order[1:])]
    for variant in benchmark.CONTEXT_ABLATION_VARIANTS:
        assert [sum(order[place] == variant for order in orders) for place in range(3)] == [2, 2, 2]
        assert {pairs.count((variant, other)) for other in benchmark.CONTEXT_ABLATION_VARIANTS if other != variant} == {2}
