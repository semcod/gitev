"""Offline tests for gitev.projan.upstream_contract (PLF-046)."""
from __future__ import annotations

import hashlib

import pytest

from gitev.projan.upstream_contract import (
    GITEV_SCAN_SCHEMA,
    PROJAN_CONTRACT_SCHEMA,
    normalize_shotgun_smells,
    to_advisory_scan,
    validate_projan_contract,
)


def _h(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sample_contract(*, root: str = "/work/.worktrees/ticket-123--demo/app", code_executed: bool = False) -> dict:
    return {
        "schema": PROJAN_CONTRACT_SCHEMA,
        "contract_version": "1.0.0",
        "scope": {"root": root, "source_files": ["pkg/mod.py"], "test_files": ["tests/test_mod.py"]},
        "snapshot": {
            "config_sha256": _h("cfg"),
            "sources_sha256": _h("src"),
            "tests_sha256": _h("tst"),
            "tool_versions": {"code2llm": "0.5.183"},
        },
        "functions": [
            {
                "id": _h("pkg/mod.py::compute"),
                "file": "pkg/mod.py",
                "line": 12,
                "symbol": "compute",
                "qualified_name": "pkg.mod::compute",
                "language": "python",
                "metrics": {"lines": 8},
            }
        ],
        "metrics": {"function_count": 1},
        "provenance": {"mode": "read_only", "toon_generated": False},
        "partial_errors": [],
        "code_executed": code_executed,
    }


def test_to_advisory_scan_accepts_worktree_ancestor_without_toon() -> None:
    scan = to_advisory_scan(_sample_contract())
    assert scan["schema"] == GITEV_SCAN_SCHEMA
    assert scan["toon_generated"] is False
    assert scan["execution_authorized"] is False
    assert scan["publication_authorized"] is False
    assert scan["dispatched_count"] == 0
    assert scan["status"] == "clarify"
    assert len(scan["candidates"]) == 1
    assert scan["candidates"][0]["symbol"] == "compute"


def test_validate_projan_contract_rejects_code_executed_and_bad_schema() -> None:
    with pytest.raises(ValueError, match="code"):
        validate_projan_contract(_sample_contract(code_executed=True))
    bad = _sample_contract()
    bad["schema"] = "legacy/v0"
    with pytest.raises(ValueError, match="projan.analysis-contract/v1"):
        validate_projan_contract(bad)


def test_normalize_shotgun_smells_is_deterministic() -> None:
    smells = [
        {
            "name": "Shotgun Surgery: state",
            "type": "shotgun_surgery",
            "file": "b.py",
            "line": 20,
            "context": {"affected_functions": {"z", "a", "m"}},
        },
        {
            "name": "Shotgun Surgery: cfg",
            "type": "shotgun_surgery",
            "file": "a.py",
            "line": 5,
            "context": {"affected_functions": ["c", "b", "a"]},
        },
    ]
    out = normalize_shotgun_smells(smells)
    assert [s["file"] for s in out] == ["a.py", "b.py"]
    assert out[0]["context"]["affected_functions"] == ["a", "b", "c"]
    assert out[1]["context"]["affected_functions"] == ["a", "m", "z"]
