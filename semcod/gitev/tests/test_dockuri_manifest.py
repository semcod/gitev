"""Conformance tests for the closed DockURI v1 pure catalog."""

from __future__ import annotations

import importlib
import json
import sys
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_PATH = REPO_ROOT / "src" / "dockuri.json"
GITEV_PKG_ROOT = REPO_ROOT / "semcod" / "gitev"
URIOPS_PKG_ROOT = REPO_ROOT / "semcod" / "uriops"

EXPECTED_SCHEMA = "wellmanifest.dockuri/manifest/v1"
EXPECTED_APP = "semcod-gitev"
EXPECTED_VERSION = "1.0.0"
EXPECTED_REPOSITORY = "https://github.com/semcod/gitev"
EXPECTED_AUTHORITY = "catalog_only_no_execution_grant"
EXPECTED_URI_PREFIX = "proc://semcod-gitev/"
ALLOWED_EFFECTS = frozenset({"pure"})


def _load_manifest() -> dict[str, Any]:
    raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = "Manifest root must be a JSON object"
        raise TypeError(msg)
    return raw


def _resolve_runtime_ref(runtime_ref: str) -> Callable[..., Any]:
    for root in (str(GITEV_PKG_ROOT), str(URIOPS_PKG_ROOT)):
        if root not in sys.path:
            sys.path.insert(0, root)

    rel_path, symbol_name = runtime_ref.split(":", maxsplit=1)
    prefix = "semcod/gitev/"
    if not rel_path.startswith(prefix):
        msg = f"Unexpected runtime ref root: {runtime_ref}"
        raise ValueError(msg)
    module_path = rel_path[len(prefix) :].removesuffix(".py")
    module_name = module_path.replace("/", ".")
    module = importlib.import_module(module_name)
    target = getattr(module, symbol_name)
    if not callable(target):
        msg = f"Runtime ref is not callable: {runtime_ref}"
        raise TypeError(msg)
    return target  # type: ignore[no-any-return]


class TestDockuriManifest(unittest.TestCase):
    def test_manifest_structure_and_closed_schemas(self) -> None:
        manifest = _load_manifest()

        self.assertEqual(manifest["schema"], EXPECTED_SCHEMA)
        self.assertEqual(manifest["app"], EXPECTED_APP)
        self.assertEqual(manifest["version"], EXPECTED_VERSION)
        self.assertEqual(manifest["repository"], EXPECTED_REPOSITORY)
        self.assertEqual(manifest["authority"], EXPECTED_AUTHORITY)
        self.assertIs(manifest["grants_execution_authority"], False)

        operations = manifest["operations"]
        self.assertIsInstance(operations, list)
        self.assertEqual(len(operations), 6)

        seen_ids: set[str] = set()
        seen_uris: set[str] = set()
        for op in operations:
            self.assertIsInstance(op, dict)
            op_id = op["id"]
            uri = op["uri"]
            description = op["description"]
            effects = op["effects"]
            runtime_ref = op["runtimeRef"]
            input_schema = op["inputSchema"]

            self.assertIsInstance(op_id, str)
            self.assertTrue(op_id)
            self.assertNotIn(op_id, seen_ids)
            seen_ids.add(op_id)

            self.assertIsInstance(uri, str)
            self.assertTrue(uri.startswith(EXPECTED_URI_PREFIX))
            self.assertTrue(uri.endswith("/v1"))
            self.assertNotIn(uri, seen_uris)
            seen_uris.add(uri)

            self.assertIsInstance(description, str)
            self.assertTrue(description)

            self.assertIsInstance(effects, list)
            self.assertEqual(effects, ["pure"])
            self.assertTrue(set(effects).issubset(ALLOWED_EFFECTS))

            self.assertIsInstance(runtime_ref, str)
            self.assertIn(":", runtime_ref)
            rel_path, symbol_name = runtime_ref.split(":", maxsplit=1)
            self.assertTrue((REPO_ROOT / Path(*rel_path.split("/"))).is_file())
            self.assertTrue(symbol_name)

            self.assertIsInstance(input_schema, dict)
            self.assertEqual(input_schema["type"], "object")
            self.assertIs(input_schema["additionalProperties"], False)
            self.assertIsInstance(input_schema["properties"], dict)

    def test_runtime_refs_resolve_and_invoke_all_six_operations(self) -> None:
        manifest = _load_manifest()
        by_id: dict[str, Callable[..., Any]] = {}
        for op in manifest["operations"]:
            by_id[op["id"]] = _resolve_runtime_ref(op["runtimeRef"])

        digest_strict = by_id["digest_gitev_json_strict"]
        digest_a = digest_strict({"b": 2, "a": 1})
        digest_b = digest_strict({"a": 1, "b": 2})
        self.assertEqual(digest_a, digest_b)
        self.assertEqual(len(digest_a), 64)
        self.assertTrue(all(ch in "0123456789abcdef" for ch in digest_a))
        with self.assertRaises(ValueError):
            digest_strict({"bad": float("nan")})

        digest_compact = by_id["digest_gitev_json_compact"]
        self.assertEqual(digest_compact({"b": 2, "a": 1}), digest_a)

        g_base = {
            "schema": "grapholog.graph.v1",
            "nodes": [
                {"id": "p1", "kind": "project", "label": "org/a"},
                {"id": "p2", "kind": "project", "label": "org/b"},
                {
                    "id": "s1",
                    "kind": "symbol",
                    "project_id": "p1",
                    "path": "m.py",
                    "symbol": {"qualname": "f"},
                },
                {
                    "id": "s2",
                    "kind": "symbol",
                    "project_id": "p2",
                    "path": "n.py",
                    "symbol": {"qualname": "g"},
                },
            ],
            "edges": [{"source": "s1", "target": "s2", "kind": "calls"}],
        }
        g_exp = {
            "schema": "grapholog.graph.v1",
            "nodes": [
                {"id": "p1", "kind": "project", "label": "org/a"},
                {
                    "id": "s1",
                    "kind": "symbol",
                    "project_id": "p1",
                    "path": "m.py",
                    "symbol": {"qualname": "f"},
                },
                {
                    "id": "s2",
                    "kind": "symbol",
                    "project_id": "p1",
                    "path": "n.py",
                    "symbol": {"qualname": "g"},
                },
            ],
            "edges": [{"source": "s1", "target": "s2", "kind": "calls"}],
        }

        normalize_graph = by_id["normalize_gitev_convergence_graph"]
        owners, edges = normalize_graph(g_base)
        self.assertEqual(len(owners), 2)
        self.assertEqual(len(edges), 1)
        self.assertEqual(next(iter(edges))[2], "calls")

        compare_convergence = by_id["compare_gitev_convergence"]
        cmp_res = compare_convergence(g_base, g_exp, g_exp)
        self.assertEqual(cmp_res["direction"], "improved")
        self.assertIs(cmp_res["execution_authorized"], False)
        self.assertIs(cmp_res["behavioral_verified"], False)

        from gitev import parallel_strategy

        head = "a" * 40
        baseline_wt = {"repo-a": {"head": head, "baseline_commit": head, "changes": []}}
        worktrees: dict[str, Any] = {"baseline": baseline_wt}
        rows = []
        for idx, strategy in enumerate(parallel_strategy.STRATEGIES):
            worktrees[strategy] = {
                "repo-a": {"head": head, "baseline_commit": head, "changes": ["a.py"]}
            }
            rows.append(
                {
                    "strategy": strategy,
                    "status": "pass",
                    "calls": idx + 1,
                    "tokens": (idx + 1) * 100,
                    "seconds": 0.5 + idx,
                }
            )
        select_candidate = by_id["select_gitev_strategy_candidate"]
        sel = select_candidate(
            {
                "validation": "exact_bytes_and_syntax_only",
                "rows": rows,
                "worktrees": worktrees,
            }
        )
        self.assertEqual(sel["status"], "experimental_candidate")
        self.assertEqual(sel["winner"], "deterministic")
        self.assertIs(sel["execution_authorized"], False)
        self.assertIs(sel["publication_authorized"], False)

        project_decisions = by_id["project_gitev_architecture_decisions"]
        arch_report = {
            "pareto": ["louvain"],
            "variants": [
                {
                    "algorithm": "louvain",
                    "candidates": [
                        {
                            "entities": ["org/a/m.py::f", "org/a/n.py::g"],
                            "internal_edges": 2,
                            "incoming_edges": 0,
                            "outgoing_edges": 1,
                        }
                    ],
                }
            ],
        }
        proj = project_decisions(
            arch_report,
            "0" * 64,
            ["scope://github.com/org/a"],
        )
        self.assertEqual(len(proj["candidates"]), 1)
        self.assertEqual(proj["options"], ["0", "MORE_EVIDENCE", "STOP"])
        self.assertEqual(proj["scopes"], ["scope://github.com/org/a"])


if __name__ == "__main__":
    unittest.main()
