import json
import subprocess
import sys

import pytest

from gitev import ask


CASES = [
    ("Pokaż aktualne refaktoryzacje", ["gitev", "status"]),
    ("please show sessions?", ["gitev", "status"]),
    ("pokaz zadania gitev", ["gitev", "tasks"]),
    ("pokaż aktualnie wykonywane zadania", ["gitev", "tasks", "--status", "in_progress"]),
    ("Zleć refaktoryzację semcod/Koru", ["gitev", "request", "semcod/Koru"]),
    ("plan refactoring semcod/gitev", ["gitev", "request", "semcod/gitev"]),
]


@pytest.mark.parametrize("prompt, argv", CASES)
def test_native_preview(monkeypatch, prompt, argv):
    monkeypatch.setattr(ask, "_apifit", lambda: None)
    result = ask.preview(prompt)
    assert result["argv"] == argv and result["source"] == "native" and result["executed"] is False


@pytest.mark.parametrize("prompt, argv", CASES)
def test_optional_apifit_parity(monkeypatch, prompt, argv):
    pytest.importorskip("apifit.ask")
    with monkeypatch.context() as native:
        native.setattr(ask, "_apifit", lambda: None)
        result = ask.preview(prompt)
    actual = ask.preview(prompt)
    assert actual == {**result, "source": "apifit"} and actual["argv"] == argv


@pytest.mark.parametrize("prompt", [
    "pokaż sesje; rm", "request refactoring --help", "request refactoring semcod/../x",
    "request refactoring semcod/gitev --submit", "show sessions\nshow tasks", "stop session",
])
def test_unknown_or_unsafe_query_is_rejected(monkeypatch, prompt):
    monkeypatch.setattr(ask, "_apifit", lambda: pytest.fail("must reject before ApiFit"))
    with pytest.raises(ValueError):
        ask.preview(prompt)


def test_apifit_cannot_change_effect_or_arguments(monkeypatch):
    monkeypatch.setattr(ask, "_apifit", lambda: lambda *_: {
        "schema": "apifit/ask/v1", "operation": "gitev.status", "executed": False,
        "argv": ["gitev", "stop"],
    })
    with pytest.raises(ValueError, match="conflicting ApiFit"):
        ask.preview("show sessions")


def test_status_read_uses_existing_runtime(tmp_path, capsys):
    from gitev.runtime_launcher import main as runtime

    root = tmp_path / "root"
    source, target = root / "source", root / "target"
    source.mkdir(parents=True)
    target.mkdir()
    state = tmp_path / "state"
    assert runtime(["init", "--root", str(root), "--source", str(source), "--target", str(target),
                    "--state", str(state)]) == 0
    capsys.readouterr()
    assert ask.main(["ask", "pokaż sesje", "--config", str(state / "runtime.json"), "--run"]) == 0
    assert json.loads(capsys.readouterr().out)["sessions"] == []
    assert ask.main(["ask", "show sessions", "--submit"]) == 2


def test_task_request_is_inert_without_submit(monkeypatch):
    monkeypatch.setattr(ask, "_store", lambda *_: pytest.fail("preview must not open the queue"))
    result = ask.request("semcod/gitev")
    assert result["executed"] is False and result["objective"] == "hotspot-refactor-plan"


def test_real_planfile_read_and_deduplicated_submit(tmp_path, monkeypatch):
    planfile = pytest.importorskip("planfile")
    pytest.importorskip("planfile.cli.groups.dsl.ask_read")
    monkeypatch.delenv("PLANFILE_OPERATIONAL_STORE_ROOT", raising=False)
    monkeypatch.delenv("PLANFILE_OPERATIONAL_STORE", raising=False)
    root = tmp_path / "project"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", "https://github.com/semcod/example.git"], check=True)
    with pytest.raises(ValueError):
        ask.tasks(root)
    assert not (root / ".planfile").exists()
    planfile.Planfile(str(root))
    first = ask.request("semcod/example", project=root, submit=True)
    second = ask.request("semcod/example", project=root, submit=True)
    assert first["created"] is True and second["created"] is False
    assert first["ticket_id"] == second["ticket_id"] and first["queued"]
    before = {p.relative_to(root): p.read_bytes() for p in (root / ".planfile").rglob("*") if p.is_file()}
    result = ask.tasks(root)
    after = {p.relative_to(root): p.read_bytes() for p in (root / ".planfile").rglob("*") if p.is_file()}
    assert before == after
    assert result["tickets"] == [{"id": first["ticket_id"], "status": "open", "name": first["name"]}]
    assert ask.tasks(root, "in_progress")["tickets"] == []
    with pytest.raises(ValueError, match="does not match"):
        ask.request("semcod/other", project=root, submit=True)


def test_api_registry_cli_entrypoint(capsys, monkeypatch):
    from gitev import main

    monkeypatch.setattr(sys, "argv", ["gitev", "api-registry"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    assert len(json.loads(capsys.readouterr().out)["endpoints"]) == 4
