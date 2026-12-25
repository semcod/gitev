"""Only a Code DSL symbol that exists in the pinned commit becomes a slice target."""
import copy
import json
import subprocess

import pytest

from gitev.code_dsl_targets import confirm_symbols, main
from gitev.fingerprints import digest_bytes
from gitev.slm import plan

SOURCE = b'''import functools


@functools.cache
def total(items):
    return sum(items)


class Cart:
    def total(self):
        return 0


def twice():
    return 1


def twice():
    return 2
'''


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    (root / "shop").mkdir(parents=True)
    (root / "shop/cart.py").write_bytes(SOURCE)
    (root / "shop/link.py").symlink_to("cart.py")
    (root / "shop/broken.py").write_bytes(b"def total(:\n")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "one")
    return root, git(root, "rev-parse", "HEAD")


def document(revision, name="total", line=3, path="shop/cart.py", data=SOURCE, **symbol):
    uri = f"file:///workspace/demo/{path}"
    return {"schema": "wellmanifest.code/json/v1", "documents": [
        {"kind": "workspace", "workspaceId": "code://workspace/demo", "rootUri": "file:///workspace/demo"},
        {"kind": "snapshot", "workspaceId": "code://workspace/demo", "operation": "document_symbols", "stale": False,
         "subject": {"workspaceRevision": revision, "dirty": False,
                     "documents": [{"artifactUri": uri, "version": 1, "digest": "sha256:" + digest_bytes(data)}]},
         "results": {"symbols": [{"language": "python", "kind": "function", "qualifiedName": name, "location": {
             "artifactUri": uri, "range": {"start": {"line": line, "character": 0}, "end": {"line": line, "character": 1}}},
             **symbol}]}}]}


@pytest.mark.parametrize(("name", "line", "expected"), [
    ("total", 3, ("total", 4, 6)), ("total", 4, ("total", 4, 6)), ("cart.total", 4, ("total", 4, 6)),
    ("shop.cart.total", 4, ("total", 4, 6)), ("Cart.total", 9, ("Cart.total", 10, 11))])
def test_symbol_in_the_commit_becomes_a_target_with_evidence(repo, name, line, expected):
    root, revision = repo
    report = confirm_symbols(document(revision, name, line), root, revision)
    assert [(row["symbol"], row["first"], row["last"]) for row in report["confirmed"]] == [expected]
    assert report["rejected"] == []
    assert (report["conformance"]["status"], report["code_test"]["status"]) == ("NOT_RUN", "NOT_RUN")
    assert report["execution_authorized"] is False
    assert all(value >= 0 for value in report["timing"].values())


@pytest.mark.parametrize(("change", "reason"), [
    ({"name": "missing"}, "symbol_not_found"),
    ({"name": "other.total", "line": 4}, "symbol_not_found"),
    ({"name": "twice", "line": 13}, "ambiguous_symbol"),
    ({"line": 9}, "line_mismatch"),
    ({"data": b"other"}, "digest_mismatch"),
    ({"language": "rust"}, "unsupported_language"),
    ({"path": "shop/none.py"}, "not_in_commit"),
    ({"path": "shop/link.py"}, "not_in_commit"),
    ({"path": "shop"}, "not_in_commit"),
    ({"path": "shop/broken.py", "data": b"def total(:\n"}, "not_parsable"),
    ({"path": "../repo/shop/cart.py"}, "outside_workspace"),
    ({"path": "shop/%2e%2e/cart.py"}, "outside_workspace"),
    ({"path": ".git/config"}, "outside_workspace"),
    ({"location": None}, "malformed"),
])
def test_unconfirmed_symbol_never_becomes_a_target(repo, change, reason):
    root, revision = repo
    report = confirm_symbols(document(revision, **change), root, revision)
    assert report["confirmed"] == []
    assert [row["reason"] for row in report["rejected"]] == [reason]


def test_the_snapshot_must_describe_the_pinned_commit(repo):
    root, revision = repo
    for change in ({"workspaceRevision": "0" * 40}, {"dirty": True}, {"stale": True}):
        doc = document(revision)
        snapshot = doc["documents"][1]
        (snapshot if "stale" in change else snapshot["subject"]).update(change)
        assert [row["reason"] for row in confirm_symbols(doc, root, revision)["rejected"]] == ["snapshot_not_pinned"]
    for bad in ("HEAD", revision[:12], None):
        with pytest.raises(ValueError):
            confirm_symbols(document(revision), root, bad)


def test_the_plan_accepts_the_target_and_refuses_a_changed_file(repo, tmp_path):
    root, revision = repo
    target = confirm_symbols(document(revision), root, revision)["confirmed"][0]["target"]
    assert plan(root, tmp_path / "plan", [(target, "Simplify.")])["jobs"] == 1
    (root / "shop/cart.py").write_bytes(SOURCE + b"\n# local change\n")
    # The commit is still the same, so the symbol stays confirmed, but the changed checkout cannot be planned.
    assert confirm_symbols(document(revision), root, revision)["confirmed"][0]["target"] == target
    with pytest.raises(ValueError):
        plan(root, tmp_path / "changed", [(target, "Simplify.")])


def test_conformance_is_a_separate_result(repo):
    root, revision = repo
    doc = document(revision, "missing")
    untouched = copy.deepcopy(doc)

    def valid(value):
        value.clear()
        return []

    passed = confirm_symbols(doc, root, revision, validate=valid)
    assert (passed["conformance"]["status"], passed["confirmed"]) == ("PASSED", [])
    assert doc == untouched
    failed = confirm_symbols(document(revision), root, revision, validate=lambda value: ["finding"])
    assert (failed["conformance"], failed["confirmed"]) == ({"status": "FAILED", "findings": 1}, [])
    assert failed["timing"] == {"cold_ms": None, "warm_ms": None}


def test_command_line(repo, tmp_path, capsys):
    root, revision = repo
    path = tmp_path / "doc.json"
    for name, code in (("total", 0), ("missing", 1)):
        path.write_text(json.dumps(document(revision, name)))
        assert main([str(path), "--root", str(root), "--revision", revision]) == code
        assert len(json.loads(capsys.readouterr().out)["confirmed"]) == 1 - code
    path.write_text("{}")
    with pytest.raises(SystemExit):
        main([str(path), "--root", str(root), "--revision", revision])
