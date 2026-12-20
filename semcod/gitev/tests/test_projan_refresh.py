"""Lifecycle, freshness, selection and local handoff checks without optional dependencies."""
import hashlib
import io
import json

import pytest
from gitev.projan import refresh
from gitev.projan.__main__ import main
from gitev.projan.assessment import _summarize
from gitev.projan.refresh_state import _candidates, locked

SRC = "def check(x):\n    return x\n"


def observation(source, *, line=1, name="unit.py", symbol="check"):
    sha = hashlib.sha256(source.encode()).hexdigest()
    return {
        "snapshot": sha, "providers": {"version": "test"},
        "metrics": {"files": 1, "modules": 1, "suggestions": {"god_function": 1},
                    "prefact": {"files": 1, "rules": {"print": 2}},
                    "redup": {"files": 1, "groups": []}},
        "targets": [{"file": name, "line": line, "symbol": symbol, "file_sha256": sha,
                     "cc": 16, "signals": ["high_cc"]}],
    }


@pytest.fixture
def live(tmp_path, monkeypatch):
    root, state = tmp_path / "source", tmp_path / "state"
    root.mkdir()
    path = root / "unit.py"
    path.write_text(SRC)

    def stub(project, *, cached, **opts):
        assert project == root
        text = path.read_text()
        if text == "broken":
            raise ValueError("provider failed")
        obs = observation(text, line=text.count("# preface") + 1)
        if "no signal" in text:
            obs["targets"] = []
        if obs["snapshot"] == cached:
            return {"snapshot": cached, "unchanged": True}
        return obs

    monkeypatch.setattr("gitev.projan.refresh_state.analyze", stub)
    return root, state, path


def test_moved_changed_retired_and_reintroduced_use_one_stable_identity(live):
    root, state, path = live
    initial = refresh(root, state)
    target = initial["candidates"][0]["id"]
    assert initial["delta"]["added"] == [target]
    path.write_text("# preface\n" + SRC)
    shifted = refresh(root, state)
    assert shifted["delta"] == {"moved": [target], "updated": [], "added": [], "retired": []}
    path.write_text("# preface\n" + SRC.replace("return x", "return 0"))
    assert refresh(root, state)["delta"]["updated"] == [target]
    path.write_text(SRC + "# no signal")
    assert refresh(root, state)["delta"]["retired"] == [target]
    assert not any(refresh(root, state)["delta"].values())
    path.write_text(SRC)
    again = refresh(root, state)
    assert again["snapshot"] == initial["snapshot"] and again["delta"]["added"] == [target]


def test_busy_corrupt_and_wrong_project_states_remain_untouched(live):
    root, state, _ = live
    with locked(root, state), pytest.raises(ValueError, match="in progress"):
        refresh(root, state)
    refresh(root, state)
    saved = state / "current.json"
    old = saved.read_bytes()
    other = root.parent / "other"
    other.mkdir()
    with pytest.raises(ValueError, match="wrong project"):
        refresh(other, state)
    assert saved.read_bytes() == old
    forged = json.loads(old)
    forged["data"]["candidates"] = []
    saved.write_text(json.dumps(forged))
    with pytest.raises(ValueError, match="corrupt"):
        refresh(root, state, force=True)
    assert json.loads(saved.read_bytes()) == forged


def test_state_must_be_private_and_disjoint(live):
    root, state, _ = live
    with pytest.raises(ValueError):
        refresh(root, root / "project")
    state.mkdir()
    state.chmod(0o755)
    with pytest.raises(ValueError, match="private"):
        refresh(root, state)
    link = root.parent / "link"
    link.symlink_to(state, target_is_directory=True)
    with pytest.raises(ValueError):
        refresh(root, link)
    state.chmod(0o700)
    (state / "current.json").symlink_to(root / "unit.py")
    with pytest.raises(ValueError):
        refresh(root, state)
    assert (root / "unit.py").read_text() == SRC


@pytest.mark.parametrize(("source", "line"), [
    ("@wrap\n" + SRC, 2), ("async " + SRC, 1), (SRC + "\n" + SRC, 1),
    (SRC.replace("return", "yield"), 1), ("class X:\n    def check(self): return 1\n", 2),
    (SRC, 2),
])
def test_only_unambiguous_ordinary_top_level_functions(live, source, line):
    root, _, path = live
    path.write_text(source)
    assert not _candidates(root, observation(source, line=line))


def test_never_select_tests_or_create_work_from_style_or_duplicates_alone(live):
    root, _, _ = live
    for name in ("tests/util.py", "test/tools.py", "test_app.py", "unit_test.py", "x.js"):
        assert not _candidates(root, observation(SRC, name=name))
    sample = observation(SRC)
    sample["issues"] = {"unit.py": [["print", 1], ["print", 3], ["external", 22]]}
    sample["metrics"]["redup"]["groups"] = [{"group": "duplicate", "members": [["unit.py", 1, 2, "check"]]}]
    candidate, = _candidates(root, sample)
    assert candidate["prefact"] == {"print": 1} and candidate["duplicates"] == ["duplicate"]
    sample["targets"] = []
    assert _candidates(root, sample) == []


def test_refuse_inconsistent_input_and_bad_cache_hit(live, monkeypatch):
    root, state, path = live
    original = refresh(root, state)
    path.write_text(SRC + "# next")
    with pytest.raises(ValueError, match="source changed"):
        _candidates(root, observation(SRC))
    monkeypatch.setattr("gitev.projan.refresh_state.analyze",
                        lambda *a, **k: {"snapshot": "other", "unchanged": True})
    with pytest.raises(ValueError, match="reuse"):
        refresh(root, state)
    assert json.loads((state / "current.json").read_bytes())["data"]["snapshot"] == original["snapshot"]


def test_stream_accepts_only_one_literal_per_event_and_keeps_last_good_state(live, monkeypatch, capsys):
    root, state, path = live
    args = ["--project", str(root), "--state", str(state), "--stream"]
    monkeypatch.setattr("sys.stdin", io.StringIO("refresh\n" + "x" * 32 + "refresh\nrun\nrefresh"))
    assert main(args) == 2
    new, invalid, unknown, reused = [json.loads(row) for row in capsys.readouterr().out.splitlines()]
    assert not new["cached"] and reused["cached"]
    assert invalid["status"] == unknown["status"] == "blocked"
    assert not any(x["dispatched_count"] for x in (new, invalid, unknown, reused))
    saved = (state / "current.json").read_bytes()
    path.write_text("broken")
    monkeypatch.setattr("sys.stdin", io.StringIO("refresh\n"))
    assert main(args) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "blocked"
    assert (state / "current.json").read_bytes() == saved
    path.write_text(SRC)
    monkeypatch.setattr("sys.stdin", io.StringIO("refresh\n"))
    assert main(args) == 0


def test_helper_can_move_the_problem_or_add_different_findings(live):
    root, _, _ = live
    before, after = observation(SRC), observation(SRC)
    original, = _candidates(root, before)
    before["candidates"] = [original]
    after["details"] = [{"symbol": "check", "cc": 6}, {"symbol": "_help", "cc": 8}]
    after["candidates"] = []
    assert _summarize(before, after, original, "_help")["verdict"] == "fewer_signals"
    after["candidates"] = [{**original, "symbol": "_help", "id": "new_helper"}]
    after["metrics"]["suggestions"]["data_clump"] = 2
    after["metrics"]["prefact"]["rules"]["unused"] = 1
    after["metrics"]["redup"]["groups"].append({"group": "new-group"})
    assessment = _summarize(before, after, original, "_help")
    assert assessment["verdict"] == "review_concerns"
    assert set(assessment["concerns"]) == {
        "new_flagged_function", "more_code2llm_findings", "more_prefact_findings", "more_duplicate_groups",
    }
    after["metrics"]["modules"] = 0
    with pytest.raises(ValueError, match="scope"):
        _summarize(before, after, original, "_help")
