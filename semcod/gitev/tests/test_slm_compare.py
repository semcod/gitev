import json
import subprocess

import pytest
from gitev import container_effects, side_effects
from gitev.slm.__main__ import main

IMAGE = "python@sha256:" + "a" * 64


@pytest.fixture
def comparison(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    baseline.mkdir()
    candidate.mkdir()
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps([{"id": "example", "args": [1]}]))
    argv = [
        "compare", "--baseline", str(baseline), "--candidate", str(candidate),
        "--function", "gitev.fixture:calculate", "--cases", str(cases), "--image", IMAGE,
    ]
    return baseline, candidate, argv


@pytest.mark.parametrize(("status", "exit_code"), [("match", 0), ("different", 1), ("unknown", 1)])
def test_slm_compares_independent_source_roots(comparison, monkeypatch, capsys, status, exit_code):
    baseline, candidate, argv = comparison
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        assert json.loads(kwargs["input"]) == {"id": "example", "args": [1]}
        if status == "unknown" and len(calls) == 2:
            raise subprocess.CalledProcessError(1, command)
        output = {
            "source_sha256": ("b" if len(calls) == 1 else "c") * 64,
            "result_sha256": ("d" if status == "different" and len(calls) == 2 else "a") * 64,
            "effects_sha256": "a" * 64,
        }
        return subprocess.CompletedProcess(command, 0, json.dumps(output), "")

    monkeypatch.setattr(container_effects.container_runtime, "probe", lambda _engine: {"ready": True})
    monkeypatch.setattr(container_effects.container_runtime, "execute", run)

    assert main(argv) == exit_code
    report = json.loads(capsys.readouterr().out)
    assert report["function"] == "gitev.fixture:calculate"
    assert report["cases"][0]["status"] == status
    assert report["observed_match"] is (status == "match")
    assert report["publication_authorized"] is False
    assert len(calls) == 2
    for root, command in zip((baseline, candidate), calls):
        assert f"{root}:/src:ro" in command
        assert "--network=none" in command
        assert "--pull=never" in command
        assert "_gitev_probe.side_effects" in command
        assert command[-2:] == ["--source-root", "/src"]


def test_slm_refuses_to_compare_a_root_with_itself(comparison, capsys):
    baseline, _, argv = comparison
    argv[argv.index("--candidate") + 1] = str(baseline)
    with pytest.raises(SystemExit) as result:
        main(argv)
    assert result.value.code == 2
    assert "import roots must be different" in capsys.readouterr().err


def test_probe_requires_function_to_come_from_the_selected_root(tmp_path):
    with pytest.raises(ValueError, match="mounted source tree"):
        side_effects.observe("gitev.logic_bridge:digest", {"args": [1]}, tmp_path, source_root=tmp_path)
