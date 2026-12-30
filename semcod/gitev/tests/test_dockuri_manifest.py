"""Conformance tests for the closed DockURI v1 pure catalog."""

from __future__ import annotations

import importlib
import json
import re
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


def _assert_schema_closed(schema: Any) -> None:
    if not isinstance(schema, dict) or not schema:
        raise AssertionError("outputSchema must be a non-empty dict")
    for kw in ("anyOf", "oneOf"):
        branches = schema.get(kw)
        if isinstance(branches, list) and branches:
            for branch in branches:
                _assert_schema_closed(branch)
            return
    schema_type = schema.get("type")
    if not (schema_type or "const" in schema or "enum" in schema):
        raise AssertionError(f"outputSchema missing type/const/enum: {schema!r}")
    if schema_type == "object":
        additional = schema.get("additionalProperties")
        props = schema.get("properties")
        if additional is False:
            if not isinstance(props, dict) or not props:
                raise AssertionError(f"Closed object schema needs properties: {schema!r}")
            for prop_schema in props.values():
                _assert_schema_closed(prop_schema)
        elif isinstance(additional, dict) and additional:
            _assert_schema_closed(additional)
            if isinstance(props, dict):
                for prop_schema in props.values():
                    _assert_schema_closed(prop_schema)
        else:
            raise AssertionError(f"Open object schema rejected: {schema!r}")
    elif schema_type == "array":
        items = schema.get("items")
        if not isinstance(items, dict) or not items:
            raise AssertionError(f"Open array schema rejected: {schema!r}")
        _assert_schema_closed(items)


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

            _assert_schema_closed(op.get("outputSchema"))

    def test_runtime_refs_resolve_and_invoke_all_six_operations(self) -> None:
        manifest = _load_manifest()
        by_id: dict[str, Callable[..., Any]] = {}
        schemas_by_id: dict[str, dict[str, Any]] = {}
        for op in manifest["operations"]:
            by_id[op["id"]] = _resolve_runtime_ref(op["runtimeRef"])
            schemas_by_id[op["id"]] = op["outputSchema"]

        digest_strict = by_id["digest_gitev_json_strict"]
        digest_a = digest_strict({"b": 2, "a": 1})
        digest_b = digest_strict({"a": 1, "b": 2})
        self.assertEqual(digest_a, digest_b)
        self.assertIsNotNone(
            re.fullmatch(schemas_by_id["digest_gitev_json_strict"]["pattern"], digest_a)
        )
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
        cmp_schema = schemas_by_id["compare_gitev_convergence"]
        self.assertEqual(set(cmp_res.keys()), set(cmp_schema["properties"].keys()))
        self.assertEqual(set(cmp_res["metrics"].keys()), {"baseline", "candidate", "expected"})
        self.assertIn(cmp_res["direction"], cmp_schema["properties"]["direction"]["enum"])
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
        sel_schema = schemas_by_id["select_gitev_strategy_candidate"]
        self.assertEqual(set(sel.keys()), set(sel_schema["properties"].keys()))
        self.assertIn(sel["status"], sel_schema["properties"]["status"]["enum"])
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
        proj_schema = schemas_by_id["project_gitev_architecture_decisions"]
        self.assertEqual(set(proj.keys()), set(proj_schema["properties"].keys()))
        self.assertEqual(len(proj["candidates"]), 1)
        self.assertEqual(
            set(proj["candidates"][0].keys()),
            set(proj_schema["properties"]["candidates"]["items"]["properties"].keys()),
        )
        self.assertEqual(proj["options"], ["0", "MORE_EVIDENCE", "STOP"])
        self.assertEqual(proj["scopes"], ["scope://github.com/org/a"])


if __name__ == "__main__":
    unittest.main()
