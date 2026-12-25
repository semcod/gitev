"""Repeatable synthetic SLM matrix and baseline runner over GitEv's bounded workflow."""
import argparse
import importlib.metadata
import itertools
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

from .. import analyze, container_effects, container_runtime, oqllm
from ..fingerprints import digest_bytes, digest_json_strict
from .extract import extract
from .plan import plan, read
from .preview import preview
from .run import DEFAULT_MODEL, run
from .stage import stage, stage_extraction

DEFAULT_MATRIX = Path(__file__).resolve().parents[2] / "examples" / "slm-model-matrix" / "matrix.json"
DEFAULT_LOCAL_OLLAMA_URL = oqllm.LOCAL_ORIGIN
IMAGE_PATTERN = re.compile(r"[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}")

_PROBE_SCRIPT = """import importlib, json, sys, traceback, unittest

result = {
    "compile_ok": False,
    "visible_examples_ok": None,
    "visible_examples_error": None,
    "functions": {},
    "passed": 0,
    "total": 0,
}
try:
    with open("/candidate/logic.py", "rb") as stream:
        compile(stream.read(), "/candidate/logic.py", "exec")
    result["compile_ok"] = True
except Exception as exc:
    result["compile_error"] = f"{type(exc).__name__}: {exc}"
    print(json.dumps(result))
    raise SystemExit(0)

try:
    mod_examples = importlib.import_module("test_examples")
except ModuleNotFoundError:
    mod_examples = None

if mod_examples is not None and hasattr(mod_examples, "test_examples"):
    try:
        mod_examples.test_examples()
        result["visible_examples_ok"] = True
    except Exception as exc:
        result["visible_examples_ok"] = False
        result["visible_examples_error"] = f"{type(exc).__name__}: {exc}"

behavior_mod = importlib.import_module("test_behavior")
suite = unittest.defaultTestLoader.loadTestsFromTestCase(behavior_mod.BehaviorTests)
only_symbol = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else None
for case in suite:
    name = case._testMethodName
    symbol = name[5:] if name.startswith("test_") else name
    if only_symbol is not None and symbol != only_symbol:
        continue
    test_result = unittest.TestResult()
    case.run(test_result)
    ok = test_result.wasSuccessful()
    err = None
    if not ok:
        failures = test_result.failures or test_result.errors
        err = failures[0][1].strip().splitlines()[-1] if failures else "failed"
    result["functions"][symbol] = {"passed": ok, "error": err}
    result["total"] += 1
    if ok:
        result["passed"] += 1

print(json.dumps(result))
"""


def _safe_relpath(base_dir, rel):
    """Resolve a canonical relative POSIX path inside base_dir without symlinks."""
    rel_path = Path(rel)
    if (not isinstance(rel, str) or not rel or rel_path.is_absolute()
            or rel_path.as_posix() != rel or any(part in ("", ".", "..") for part in rel_path.parts)
            or any(part.startswith(".") for part in rel_path.parts)):
        raise ValueError(f"invalid relative matrix path: {rel!r}")
    root = Path(base_dir).resolve(strict=True)
    target = root / rel_path
    if target.is_symlink() or target.resolve(strict=True) != target or not target.is_file():
        raise ValueError(f"missing or linked matrix file: {rel}")
    return target


def verify_matrix(matrix_path=DEFAULT_MATRIX):
    """Load matrix.json and verify exact SHA-256 digests of all pinned fixture files."""
    path = Path(matrix_path).resolve(strict=True)
    if path.is_symlink() or not path.is_file():
        raise ValueError("matrix manifest must be a regular file")
    raw = path.read_bytes()
    manifest = json.loads(raw)
    if not isinstance(manifest, dict) or manifest.get("schema") != "gitev.slm.model-matrix/v1":
        raise ValueError("invalid matrix schema")
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("matrix files mapping is required")
    matrix_dir = path.parent
    for rel, expected_sha in files.items():
        target = _safe_relpath(matrix_dir, rel)
        actual_sha = digest_bytes(target.read_bytes())
        if actual_sha != expected_sha:
            raise ValueError(f"matrix fixture digest mismatch for {rel}: {actual_sha} != {expected_sha}")
    return {
        "matrix": manifest,
        "matrix_dir": matrix_dir,
        "matrix_sha256": digest_bytes(raw),
        "canonical_sha256": digest_json_strict(manifest),
    }


def _git_revision(repo_root):
    root = Path(repo_root).resolve()
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.returncode != 0:
        return {"git_available": False, "head_sha": None, "dirty": None}
    status = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True)
    return {
        "git_available": True,
        "head_sha": head.stdout.strip(),
        "dirty": bool(status.stdout.strip()) if status.returncode == 0 else None,
    }


def runtime_evidence(repo_root=None):
    """Collect exact Python, GitEv checkout, and optional refactor-kernels/Sorust evidence."""
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[4]
    rk_info = {"installed": False}
    try:
        import refactor_kernels
        from sorust import verify_artifacts

        dist = importlib.metadata.distribution("refactor-kernels")
        pkg_dir = Path(refactor_kernels.__file__).resolve().parent
        artifacts_file = pkg_dir / "sorust-artifacts.json"
        verified = verify_artifacts(pkg_dir)
        rk_info = {
            "installed": True,
            "version": dist.version,
            "sorust_artifacts_sha256": digest_bytes(artifacts_file.read_bytes()) if artifacts_file.is_file() else None,
            "artifacts": [
                {"kind": item.get("kind"), "path": item.get("path"), "sha256": item.get("sha256")}
                for item in verified.get("artifacts", [])
            ],
        }
    except ModuleNotFoundError as exc:
        if exc.name != "refactor_kernels":
            raise
    return {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "gitev_checkout": _git_revision(root),
        "refactor_kernels": rk_info,
    }


def verify_sorust_runtime(matrix):
    """Verify deterministic Sorust co-change parity and gitev.analyze on synthetic events."""
    case = matrix["sorust_case"]
    events = case["events"]
    batches = [[event["repo"] + "/" + entity for entity in event["entities"]] for event in events]
    started = time.monotonic()
    analysis = analyze(events)
    analyze_ms = round((time.monotonic() - started) * 1000, 3)
    observed_counts = {
        "commits": analysis["commits"],
        "hotspots": len(analysis["hotspots"]),
        "coupling": len(analysis["coupling"]),
        "candidates": len(analysis["candidates"]),
    }
    expected_counts = case.get("expected_counts")
    if expected_counts and observed_counts != expected_counts:
        raise ValueError(f"unexpected synthetic analysis counts: {observed_counts} != {expected_counts}")
    result = {
        "events": len(events),
        "counts": observed_counts,
        "analyze_ms": analyze_ms,
        "report_sha256": digest_json_strict(analysis),
    }
    try:
        from refactor_kernels import count_cochanges
    except ModuleNotFoundError as exc:
        if exc.name != "refactor_kernels":
            raise
        result.update({"backend": "python-fallback", "native_available": False, "parity_match": None})
        return result

    t_rust = time.monotonic()
    rust_pairs = count_cochanges(batches, backend="rust")
    rust_ms = round((time.monotonic() - t_rust) * 1000, 3)
    t_ref = time.monotonic()
    ref_pairs = count_cochanges(batches, backend="reference")
    ref_ms = round((time.monotonic() - t_ref) * 1000, 3)
    parity = list(rust_pairs.items()) == list(ref_pairs.items())
    if not parity:
        raise ValueError("Sorust co-change parity mismatch against reference backend")
    result.update({
        "backend": "rust",
        "native_available": True,
        "parity_match": parity,
        "rust_ms": rust_ms,
        "reference_ms": ref_ms,
        "pairs_count": len(rust_pairs),
        "pairs_sha256": digest_json_strict([[a, b, n] for (a, b), n in rust_pairs.items()]),
    })
    return result


def verify_extraction(matrix, matrix_dir, out_dir, *, image=None, engine="docker", timeout=30, compare_runner=None):
    """Run deterministic extract + stage_extraction and optional isolated compare."""
    spec = matrix["extraction_case"]
    extract_root = (matrix_dir / spec["root"]).resolve(strict=True)
    ext_dir = out_dir / "extraction"
    staged_dir = out_dir / "extraction-staged"
    ext_receipt = extract(extract_root, ext_dir, [tuple(pair) for pair in spec["targets"]])
    stage_receipt = stage_extraction(extract_root, ext_dir, staged_dir)
    cases = json.loads((matrix_dir / spec["cases_file"]).read_bytes())
    if image:
        cmp_result = container_effects.compare(
            spec["function"],
            spec["function"],
            cases,
            left_root=extract_root,
            right_root=staged_dir,
            image=image,
            engine=engine,
            timeout=timeout,
            runner=compare_runner,
            require_local_source=True,
        )
        comparison = {
            "status": "completed",
            "schema": cmp_result["schema"],
            "image": cmp_result["image"],
            "suite_sha256": cmp_result["suite_sha256"],
            "observed_match": cmp_result["observed_match"],
            "source_changed": all(
                row["left"] and row["right"] and row["left"].get("source_sha256") != row["right"].get("source_sha256")
                for row in cmp_result["cases"]
            ),
            "cases": [{"id": row["id"], "status": row["status"]} for row in cmp_result["cases"]],
        }
    else:
        comparison = {"status": "skipped_no_image"}
    return {
        "schema": ext_receipt["schema"],
        "helpers": [h["name"] for h in ext_receipt["helpers"]],
        "changed": ext_receipt["changed"],
        "inputs": ext_receipt["inputs"],
        "staged_files": stage_receipt["files"],
        "compile_ok": True,
        "comparison": comparison,
    }


def probe_model(url, model, *, opener=None, timeout=10):
    """Query local Ollama or api.oqllm.com for exact model availability and digest metadata."""
    base = oqllm.normalize_origin(url)
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
    if oqllm.is_cloud(base):
        try:
            req = urllib.request.Request(base + "/v1/models/", headers=oqllm.headers(base))
            with opener.open(req, timeout=timeout) as response:
                data = json.load(response)
        except (OSError, ValueError, urllib.error.URLError) as exc:
            return {"available": False, "status": "unavailable", "transport": "oqllm-gateway",
                    "url": base, "model": model, "error": f"{type(exc).__name__}: {exc}"[:300]}
        for entry in data.get("data", []):
            if entry.get("id") == model:
                return {"available": True, "status": "ready", "transport": "oqllm-gateway",
                        "url": base, "model": model, "digest": entry.get("digest"), "metadata": entry}
        return {"available": False, "status": "unavailable", "transport": "oqllm-gateway",
                "url": base, "model": model, "error": f"model {model} not advertised at {base}"}

    try:
        req = urllib.request.Request(base + "/api/tags", headers={"Content-Type": "application/json"})
        with opener.open(req, timeout=timeout) as response:
            data = json.load(response)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {"available": False, "status": "unavailable", "transport": "local-ollama",
                "url": base, "model": model, "error": f"{type(exc).__name__}: {exc}"[:300]}
    for entry in data.get("models", []):
        if model in (entry.get("name"), entry.get("model")):
            return {
                "available": True,
                "status": "ready",
                "transport": "local-ollama",
                "url": base,
                "model": model,
                "digest": entry.get("digest"),
                "size": entry.get("size"),
                "modified_at": entry.get("modified_at"),
                "details": entry.get("details"),
            }
    return {"available": False, "status": "unavailable", "transport": "local-ollama",
            "url": base, "model": model, "error": f"model {model} is not available at {base}"}


def evaluate_module_root(target_root, checks_dir, *, image=None, engine="docker", timeout=30,
                         only_symbol=None, allow_local_eval=False, container_runner=None):
    """Compile and evaluate a staged module root against checks/test_behavior.py."""
    target_path = Path(target_root).resolve(strict=True)
    checks_path = Path(checks_dir).resolve(strict=True)
    if image is not None:
        if not IMAGE_PATTERN.fullmatch(image):
            raise ValueError("digest-pinned image required")
        if container_runner is None and not container_runtime.probe(engine)["ready"]:
            raise RuntimeError("container engine unavailable")
        user = f"{os.getuid()}:{os.getgid()}" if os.name == "posix" and os.getuid() else "65534:65534"
        cmd = [
            "docker", "run", "--rm", "-i", "--pull=never", "--network=none", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", f"--user={user}",
            "--cpus=1", "--memory=512m", "--pids-limit=128",
            "--tmpfs", "/work:rw,noexec,nosuid,nodev,size=64m,mode=1777", "--workdir=/work",
            "-v", f"{target_path}:/candidate:ro",
            "-v", f"{checks_path}:/checks:ro",
            "-e", "PYTHONPATH=/candidate:/checks",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            "--entrypoint", "python", image, "-", only_symbol or "",
        ]
        proc = container_runtime.execute(
            cmd, engine=engine, runner=container_runner, input=_PROBE_SCRIPT,
            text=True, capture_output=True, timeout=timeout, check=True,
        )
        payload = json.loads(proc.stdout)
        return {"mode": "container", "engine": engine, "image": image, **payload}

    if not allow_local_eval:
        return {"mode": "skipped_no_image", "compile_ok": None, "visible_examples_ok": None,
                "functions": {}, "passed": 0, "total": 0}

    with tempfile.TemporaryDirectory() as workdir:
        # Local probe uses the host paths directly (no /candidate mount).
        local_script = _PROBE_SCRIPT.replace('"/candidate/logic.py"', repr(str(target_path / "logic.py")))
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(target_path), str(checks_path)]),
               "PYTHONDONTWRITEBYTECODE": "1"}
        proc = subprocess.run(
            [sys.executable, "-", only_symbol or ""],
            input=local_script, text=True, capture_output=True, cwd=workdir, env=env,
            timeout=timeout, check=True,
        )
        payload = json.loads(proc.stdout)
        return {"mode": "local_subprocess", **payload}


def _compare_symbol(symbol, cases_map, left_root, right_root, *, image, engine, timeout, compare_runner):
    if not image:
        return {"status": "skipped_no_image"}
    cmp_result = container_effects.compare(
        f"logic:{symbol}",
        f"logic:{symbol}",
        cases_map[symbol],
        left_root=left_root,
        right_root=right_root,
        image=image,
        engine=engine,
        timeout=timeout,
        runner=compare_runner,
        require_local_source=True,
    )
    return {
        "status": "completed",
        "suite_sha256": cmp_result["suite_sha256"],
        "observed_match": cmp_result["observed_match"],
        "cases": [{"id": row["id"], "status": row["status"]} for row in cmp_result["cases"]],
    }


def _evaluate_model_outputs(pilot_root, reference_root, checks_dir, cases_map, plan_dir, pin,
                            replies_dir, out_dir, run_receipt, *, image, engine,
                            compare_timeout, allow_local_eval, compare_runner, container_runner):
    jobs = run_receipt["jobs"]
    all_written = all(job["status"] == "written" for job in jobs)
    eval_kwargs = dict(image=image, engine=engine, timeout=compare_timeout,
                       allow_local_eval=allow_local_eval, container_runner=container_runner)
    if all_written:
        preview_dir = out_dir / "preview"
        staged_dir = out_dir / "staged"
        preview_result = preview(pilot_root, plan_dir, pin, replies_dir, preview_dir)
        stage_result = stage(pilot_root, plan_dir, pin, preview_dir, staged_dir)
        eval_result = evaluate_module_root(staged_dir, checks_dir, **eval_kwargs)
        comparisons = {
            job["symbol"]: {
                "baseline_vs_candidate": _compare_symbol(
                    job["symbol"], cases_map, pilot_root, staged_dir,
                    image=image, engine=engine, timeout=compare_timeout, compare_runner=compare_runner,
                ),
                "reference_vs_candidate": _compare_symbol(
                    job["symbol"], cases_map, reference_root, staged_dir,
                    image=image, engine=engine, timeout=compare_timeout, compare_runner=compare_runner,
                ),
            }
            for job in jobs
        }
        return {
            "mode": "full_stage",
            "preview_changed": preview_result["changed"],
            "staged_files": stage_result["files"],
            "evaluation": eval_result,
            "comparisons": comparisons,
        }

    per_symbol = {}
    passed = 0
    for job in jobs:
        sym = job["symbol"]
        if job["status"] != "written":
            per_symbol[sym] = {"status": job["status"], "compile_ok": False, "passed": False,
                               "error": job.get("error")}
            continue
        p_dir = out_dir / f"preview-{sym}"
        s_dir = out_dir / f"staged-{sym}"
        preview(pilot_root, plan_dir, pin, replies_dir, p_dir, only=job["urn"])
        stage(pilot_root, plan_dir, pin, p_dir, s_dir)
        ev = evaluate_module_root(s_dir, checks_dir, only_symbol=sym, **eval_kwargs)
        sym_res = ev["functions"].get(sym, {"passed": False, "error": "missing test"})
        if sym_res.get("passed"):
            passed += 1
        per_symbol[sym] = {
            "status": "evaluated",
            "compile_ok": ev["compile_ok"],
            "visible_examples_ok": ev.get("visible_examples_ok"),
            "passed": sym_res.get("passed", False),
            "error": sym_res.get("error"),
            "baseline_vs_candidate": _compare_symbol(
                sym, cases_map, pilot_root, s_dir,
                image=image, engine=engine, timeout=compare_timeout, compare_runner=compare_runner,
            ),
            "reference_vs_candidate": _compare_symbol(
                sym, cases_map, reference_root, s_dir,
                image=image, engine=engine, timeout=compare_timeout, compare_runner=compare_runner,
            ),
        }
    return {
        "mode": "partial_stage",
        "evaluation": {"passed": passed, "total": len(jobs), "functions": per_symbol},
    }


def _summarize_jobs(jobs):
    total_ms = 0
    total_input = 0
    total_output = 0
    has_tokens = True
    rows = []
    for job in jobs:
        ms = job.get("ms")
        if isinstance(ms, int):
            total_ms += ms
        inp, out = job.get("input"), job.get("output")
        if isinstance(inp, int) and isinstance(out, int):
            total_input += inp
            total_output += out
        else:
            has_tokens = False
        rows.append({
            "id": job["id"],
            "urn": job["urn"],
            "symbol": job["symbol"],
            "status": job["status"],
            "model": job.get("model"),
            "stop": job.get("stop"),
            "ms": ms,
            "input_tokens": inp,
            "output_tokens": out,
            "warnings": job.get("warnings", []),
            "answer_sha256": job.get("answer_sha256"),
            "written_sha256": job.get("written_sha256"),
            "error": job.get("error"),
            "attempts": len(job.get("attempts", [])),
        })
    return {
        "total_ms": total_ms,
        "total_input_tokens": total_input if has_tokens else None,
        "total_output_tokens": total_output if has_tokens else None,
        "written_count": sum(1 for row in rows if row["status"] == "written"),
        "total_jobs": len(rows),
        "jobs": rows,
    }


def sanitize_report(report):
    """Strip host-specific absolute filesystem paths from a report before committing."""
    data = json.loads(json.dumps(report))
    data.pop("out_dir", None)
    return data


def run_matrix(out_dir, *, matrix_path=DEFAULT_MATRIX, model=DEFAULT_MODEL,
               url=DEFAULT_LOCAL_OLLAMA_URL, image=None, engine="docker", timeout=None,
               compare_timeout=30, offline=False, allow_local_eval=False, opener=None,
               compare_runner=None, container_runner=None, repo_root=None):
    """Execute the full versioned synthetic SLM matrix and write report.json into out_dir."""
    out_path = Path(out_dir).resolve()
    out_path.mkdir(mode=0o700, parents=True, exist_ok=False)

    verified = verify_matrix(matrix_path)
    matrix = verified["matrix"]
    matrix_dir = verified["matrix_dir"]
    gen = matrix["generation_options"]
    effective_timeout = timeout if timeout is not None else gen["timeout"]

    pilot_root = (matrix_dir / matrix["slm_plan"]["root"]).resolve(strict=True)
    reference_root = (matrix_dir / matrix["reference_root"]).resolve(strict=True)
    checks_dir = (matrix_dir / matrix["checks_root"]).resolve(strict=True)
    cases_map = json.loads((matrix_dir / matrix["cases_file"]).read_bytes())

    plan_dir = out_path / "plan"
    plan_cfg = matrix["slm_plan"]
    plan_result = plan(
        pilot_root,
        plan_dir,
        [tuple(item) for item in plan_cfg["targets"]],
        tests=plan_cfg["tests"],
        byte_limit=plan_cfg["byte_limit"],
        line_limit=plan_cfg["line_limit"],
        examples=plan_cfg["examples"],
    )
    if plan_result["pin"] != matrix["expected_plan_pin"]:
        raise ValueError(f"plan pin mismatch: {plan_result['pin']} != {matrix['expected_plan_pin']}")

    plan_manifest = json.loads(read(plan_dir, "plan.json"))
    rt_info = runtime_evidence(repo_root=repo_root)
    sorust_info = verify_sorust_runtime(matrix)
    extraction_info = verify_extraction(
        matrix, matrix_dir, out_path, image=image, engine=engine,
        timeout=compare_timeout, compare_runner=compare_runner,
    )

    oracle = {
        "baseline": evaluate_module_root(
            pilot_root, checks_dir, image=image, engine=engine, timeout=compare_timeout,
            allow_local_eval=allow_local_eval, container_runner=container_runner,
        ),
        "reference": evaluate_module_root(
            reference_root, checks_dir, image=image, engine=engine, timeout=compare_timeout,
            allow_local_eval=allow_local_eval, container_runner=container_runner,
        ),
    }

    if offline:
        model_run = {"status": "skipped_offline", "model": model, "url": oqllm.normalize_origin(url)}
    else:
        probe = probe_model(url, model, opener=opener)
        if not probe["available"]:
            model_run = {"status": "unavailable", "probe": probe}
        else:
            replies_dir = out_path / "replies"
            run_receipt = run(
                pilot_root,
                plan_dir,
                plan_result["pin"],
                replies_dir,
                model=model,
                url=url,
                num_predict=gen["num_predict"],
                timeout=effective_timeout,
                opener=opener,
            )
            (out_path / "run.json").write_text(json.dumps(run_receipt, indent=2, ensure_ascii=False) + "\n")
            outcome = _evaluate_model_outputs(
                pilot_root, reference_root, checks_dir, cases_map, plan_dir, plan_result["pin"],
                replies_dir, out_path, run_receipt, image=image, engine=engine,
                compare_timeout=compare_timeout, allow_local_eval=allow_local_eval,
                compare_runner=compare_runner, container_runner=container_runner,
            )
            model_run = {
                "status": "completed",
                "probe": probe,
                "options": run_receipt["options"],
                "model_digest": run_receipt["model_digest"],
                "summary": _summarize_jobs(run_receipt["jobs"]),
                "outcome": outcome,
            }

    report = {
        "schema": "gitev.slm.model-matrix-report/v1",
        "matrix": {
            "id": matrix["id"],
            "planfile_ticket": matrix["planfile_ticket"],
            "parent_ticket": matrix["parent_ticket"],
            "matrix_sha256": verified["matrix_sha256"],
            "canonical_sha256": verified["canonical_sha256"],
            "files": matrix["files"],
            "prior_pilot_provenance": matrix["prior_pilot_provenance"],
        },
        "plan": {
            "pin": plan_result["pin"],
            "jobs": len(plan_manifest["jobs"]),
            "inputs": plan_manifest["inputs"],
        },
        "runtime": rt_info,
        "sorust": sorust_info,
        "extraction": extraction_info,
        "oracle": oracle,
        "model_run": model_run,
        "out_dir": str(out_path),
        "behavioral_verified": False,
        "execution_authorized": False,
        "publication_authorized": False,
    }
    (out_path / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


CONTEXT_ABLATION_VARIANTS = ("none", "apifit_minimal", "evidence_bundle")
HOLDOUT_POLICY = "frozen_read_only"
_SHA256_HEX_RE = re.compile(r"[a-f0-9]{64}")


def _holdout_digests(matrix_dir, matrix):
    files = matrix.get("files") or {}
    targets = [matrix.get("behavior_test_file"), matrix.get("cases_file")]
    digests = {}
    for rel in targets:
        if not rel or rel not in files:
            raise ValueError(f"missing pinned holdout entry in matrix: {rel!r}")
        target = _safe_relpath(matrix_dir, rel)
        actual = digest_bytes(target.read_bytes())
        if actual != files[rel]:
            raise ValueError(f"holdout drift detected for {rel}: {actual} != {files[rel]}")
        digests[rel] = actual
    return digests


def build_context_ablation_plan(matrix_path=DEFAULT_MATRIX, *, model=DEFAULT_MODEL,
                                apifit_context_sha256=None, evidence_bundle_sha256=None):
    """Extend PLF-049 matrix with comparable context-ablation variants and a frozen holdout lock."""
    verified = verify_matrix(matrix_path)
    matrix = verified["matrix"]
    holdout = _holdout_digests(verified["matrix_dir"], matrix)
    context_map = {
        "none": None,
        "apifit_minimal": apifit_context_sha256,
        "evidence_bundle": evidence_bundle_sha256,
    }
    shared_controls = {
        "model": model,
        "matrix_id": matrix["id"],
        "planfile_ticket": matrix["planfile_ticket"],
        "matrix_sha256": verified["matrix_sha256"],
        "plan_pin": matrix["expected_plan_pin"],
        "generation_options": dict(matrix["generation_options"]),
        "holdout_policy": HOLDOUT_POLICY,
        "holdout_digests": holdout,
    }
    variants = []
    for name in CONTEXT_ABLATION_VARIANTS:
        ctx_sha = context_map[name]
        if ctx_sha is not None and not (isinstance(ctx_sha, str) and _SHA256_HEX_RE.fullmatch(ctx_sha)):
            raise ValueError(f"invalid SHA-256 digest for context variant {name!r}")
        context_available = (name == "none") or (ctx_sha is not None)
        variants.append({
            "variant": name,
            "context_sha256": ctx_sha,
            "context_available": context_available,
            "status": "READY_NOT_RUN" if context_available else "BLOCKED_MISSING_CONTEXT",
            "first_attempt": {"passed": None, "total": None, "status": "NOT_RUN"},
            "retry": {"passed": None, "total": None, "status": "NOT_RUN"},
            "abstention": {"count": None, "total": None, "status": "NOT_RUN"},
            "cost": {
                "input_tokens": None,
                "output_tokens": None,
                "total_ms": None,
                "estimated_usd": None,
                "status": "NOT_RUN",
            },
        })
    return {
        "schema": "gitev.slm.context-ablation-plan/v1",
        "extends_matrix_schema": matrix["schema"],
        "planfile_ticket": matrix["planfile_ticket"],
        "shared_controls": shared_controls,
        # Job number i uses row i modulo 6. Equal positions need a multiple of 6 jobs or repeated rounds.
        "call_order": [list(order) for order in itertools.permutations(CONTEXT_ABLATION_VARIANTS)],
        "variants": variants,
        "live_model_executed": False,
        "publication_authorized": False,
    }


def score_context_ablation_variant(ablation_plan, variant, *, model, matrix_sha256,
                                   generation_options, holdout_digests, first_attempt_jobs,
                                   retry_jobs=(), abstention_count=0, estimated_usd=None):
    """Aggregate one variant's separated metrics while enforcing shared controls and frozen holdout.

    A reused reply (``status`` "kept" or "kept_reused") and a transport error ("error") are not results of this
    run of the model, so a variant that has one is not ``comparable``. An unknown time or token count makes the sum null.
    """
    if variant not in CONTEXT_ABLATION_VARIANTS:
        raise ValueError(f"unknown context ablation variant: {variant!r}")
    controls = ablation_plan["shared_controls"]
    if model != controls["model"]:
        raise ValueError(f"model mismatch: {model!r} != {controls['model']!r}")
    if matrix_sha256 != controls["matrix_sha256"]:
        raise ValueError("matrix_sha256 mismatch across ablation variants")
    if dict(generation_options) != dict(controls["generation_options"]):
        raise ValueError("generation_options mismatch (seed/temperature/limits must match)")
    if dict(holdout_digests) != dict(controls["holdout_digests"]):
        raise ValueError("holdout drift detected; frozen holdout must remain unchanged")
    if isinstance(abstention_count, bool) or not isinstance(abstention_count, int) or abstention_count < 0:
        raise ValueError("abstention_count must be a non-negative integer")

    first_list = list(first_attempt_jobs)
    retry_list = list(retry_jobs)
    total_jobs = len(first_list)
    if abstention_count > total_jobs:
        raise ValueError("abstention_count cannot exceed total first-attempt jobs")

    def _bucket(rows):
        passed = sum(1 for row in rows if row.get("passed") is True)
        return {"passed": passed, "total": len(rows), "status": "SCORED" if rows else "EMPTY"}

    all_rows = first_list + retry_list

    def _count(*statuses):
        return sum(1 for row in all_rows if row.get("status") in statuses)

    def _sum(field):
        values = [row.get(field) for row in all_rows]
        return sum(values) if values and all(type(value) is int for value in values) else None

    replayed, errors = _count("kept", "kept_reused"), _count("error")
    measured = {field: _sum(field) for field in ("input_tokens", "output_tokens", "ms")}
    return {
        "schema": "gitev.slm.context-ablation-score/v2",
        "planfile_ticket": controls["planfile_ticket"],
        "variant": variant,
        "holdout_frozen_verified": True,
        "first_attempt": _bucket(first_list),
        "retry": _bucket(retry_list),
        "abstention": {"count": abstention_count, "total": total_jobs, "status": "SCORED"},
        "replayed": {"count": replayed, "total": len(all_rows)},
        "errors": {"count": errors, "total": len(all_rows)},
        "comparable": bool(first_list) and replayed == 0 and errors == 0,
        "cost": {
            "input_tokens": measured["input_tokens"],
            "output_tokens": measured["output_tokens"],
            "total_ms": measured["ms"],
            "estimated_usd": estimated_usd,
            "status": "INCOMPLETE" if None in measured.values() else "SCORED",
        },
        "publication_authorized": False,
    }


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--matrix", type=Path, default=DEFAULT_MATRIX)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--model", default=DEFAULT_MODEL)
    cli.add_argument("--url", default=DEFAULT_LOCAL_OLLAMA_URL)
    cli.add_argument("--image", help="digest-pinned Python image for isolated container evaluation")
    cli.add_argument("--engine", choices=["docker", "podman"], default="docker")
    cli.add_argument("--timeout", type=int, default=300)
    cli.add_argument("--compare-timeout", type=float, default=30)
    cli.add_argument("--offline", action="store_true")
    cli.add_argument("--write-report", type=Path, help="optional path to write a path-sanitized report JSON")
    args = cli.parse_args(argv)
    try:
        report = run_matrix(
            args.out,
            matrix_path=args.matrix,
            model=args.model,
            url=args.url,
            image=args.image,
            engine=args.engine,
            timeout=args.timeout,
            compare_timeout=args.compare_timeout,
            offline=args.offline,
        )
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        cli.error(str(exc))
    if args.write_report is not None:
        args.write_report.parent.mkdir(parents=True, exist_ok=True)
        args.write_report.write_text(
            json.dumps(sanitize_report(report), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(sanitize_report(report), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
