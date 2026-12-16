"""Explicit Python inputs only. The dispatcher retains the manifest pin."""
import json
from collections import defaultdict
from itertools import islice
from pathlib import Path

from ..fingerprints import digest_bytes, digest_json_strict
from .focus import commands, examples_for, focus, index_tests
from .guidance import Guidance
from .slices import FEEDBACK, requests, target_parts, wire

MAX_FILE = 4_000_000
MAX_INPUT = 32_000_000
MAX_JOBS = 512


def read(root, rel, limit=MAX_FILE):
    root = Path(root).resolve(strict=True)
    name = Path(rel)
    if (name.is_absolute() or not name.parts or name.as_posix() != rel
            or any(p.startswith((".", "-")) for p in name.parts)
            or any(c in rel for c in ("\\", ":", "\n", "\r", "\0"))):
        raise ValueError("use a canonical relative path")
    path = root / name
    if (path.resolve(strict=True) != path or not path.is_file()
            or path.stat().st_nlink != 1 or path.stat().st_size > limit):
        raise ValueError("expected bounded, unlinked regular input")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit or b"\0" in data:
        raise ValueError("oversized or binary input")
    return data


def inputs(root, paths):
    result = {}
    total = 0
    for path in sorted(paths):
        if not path.endswith(".py"):
            raise ValueError("only Python inputs are supported")
        data = read(root, path)
        total += len(data)
        if total > MAX_INPUT:
            raise ValueError("input set exceeds 32 MB, split the plan")
        result[path] = data
    return result


def write(root, rel, data):
    dest = root / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)


def encoded(value):
    return json.dumps(value, indent=2, ensure_ascii=False).encode() + b"\n"


def plan(root, out, targets, *, tests=(), support=(), coverage=None,
         byte_limit=4096, line_limit=60, examples=False, retry=None,
         references=(), records=(), environment=None, extract=False, optional=()):
    """targets is a list of (file, goal) or (file#Lstart-Lend, goal) pairs."""
    if not 1 <= byte_limit <= 8192 or not 1 <= line_limit <= 200:
        raise ValueError("invalid prompt budget")
    if retry and (len(retry) != 2 or retry[1] not in FEEDBACK):
        raise ValueError("invalid retry reason")
    tests, support = set(tests), set(support)
    optional = sorted(set(optional))
    if any(not name.isidentifier() for name in optional):
        raise ValueError("optional dependencies are top-level package names")
    groups = defaultdict(list)
    for target, goal in targets:
        path, first, last, expected = target_parts(target)
        groups[path].append((first, last, expected, goal))
    if not groups or groups.keys() & (tests | support):
        raise ValueError("provide targets disjoint from test and support files")
    references = set(references)
    if references & (groups.keys() | tests | support):
        raise ValueError("references must be separate from test, support and target files")
    source = inputs(root, groups.keys() | tests | support | references)
    guide = Guidance({key: source[key] for key in references}, records, environment) if references else None
    index, samples = index_tests({key: source[key] for key in tests}, examples)
    prompts, jobs = {}, []
    seen = 0
    for path in sorted(groups):
        cases = examples_for(path, groups, samples)
        requests_for_file = requests(path, source[path], groups[path], byte_limit, line_limit, cases, retry, guide,
                                     extract)
        found = list(islice(requests_for_file, MAX_JOBS + 1 - seen))
        seen += len(found)
        if seen > MAX_JOBS:
            raise ValueError(f"split plan into groups of at most {MAX_JOBS} requests")
        previous = 0
        for job, messages in sorted(found, key=lambda pair: pair[0]["first"]):
            if job["id"] in prompts:
                continue
            if job["first"] <= previous:
                raise ValueError("overlapping edits")
            previous = job["last"]
            job["tests"] = focus(job, index, coverage or {}, source[path])
            if optional:
                job["optional"] = optional
            jobs.append(job)
            prompts[job["id"]] = messages
    if retry and not any(job["urn"] == retry[0] for job in jobs):
        raise ValueError("retry slice missing or changed")
    manifest = {
        "schema": "gitev.slm/v1", "jobs": jobs,
        "inputs": {name: digest_bytes(data) for name, data in source.items()},
        "support": sorted(support), "checks": commands(jobs),
    }
    if references:
        manifest["references"] = sorted(references)
    raw = encoded(manifest)
    if len(raw) > MAX_FILE:
        raise ValueError("manifest too large, split the plan")
    out = Path(out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for key, messages in prompts.items():
        write(out, f"jobs/{key}/messages.json", wire(messages))
    write(out, "plan.json", raw)
    return {"pin": digest_json_strict(manifest), "jobs": len(jobs),
            "publication_authorized": False}
