"""Advisory observation of trusted functions in separate temporary processes."""
import argparse
import contextlib
import hashlib
import importlib
import inspect
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from .behavioral_similarity import probe
from .logic_bridge import digest


def snapshot(root):
    result = {}
    for p in sorted(Path(root).rglob('*')):
        name = p.relative_to(root).as_posix()
        if p.is_symlink():
            result[name] = ['symlink', os.readlink(p)]
        elif p.is_file():
            with p.open('rb') as f:
                result[name] = ['file', hashlib.file_digest(f, 'sha256').hexdigest()]
        elif p.is_dir():
            result[name] = ['directory']
    return result


def observe(ref, case, root, *, source_root=None):
    before = snapshot(root); env = dict(os.environ)
    out, err = io.StringIO(), io.StringIO()
    start = time.monotonic()
    source = {}
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        module, name = ref.split(':', 1)
        function = getattr(importlib.import_module(module), name)
        if source_root is not None:
            path = Path(inspect.getfile(function)).resolve(strict=True)
            if not path.is_relative_to(source_root):
                raise ValueError('function must come from the mounted source tree')
            source['source_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        result = probe(function, case)
    after = snapshot(root)
    effects = dict(files={k: after.get(k) for k in sorted(before.keys() | after.keys()) if before.get(k) != after.get(k)}, environment={k: os.environ.get(k) for k in sorted(env.keys() | os.environ.keys()) if env.get(k) != os.environ.get(k)}, stdout=out.getvalue(), stderr=err.getvalue())
    return dict(result_sha256=result, effects_sha256=digest(effects), elapsed_ms=round((time.monotonic()-start)*1000, 3), **source)


def run(ref, case, timeout):
    with tempfile.TemporaryDirectory() as root:
        env = dict(os.environ)
        env['PYTHONPATH'] = os.pathsep.join(str(Path(p or '.').resolve()) for p in sys.path)
        try:
            proc = subprocess.run([sys.executable, '-m', 'gitev.side_effects', '--child', ref], input=json.dumps(case), text=True, capture_output=True, cwd=root, env=env, timeout=timeout, check=True)
            return json.loads(proc.stdout)
        except (subprocess.SubprocessError, ValueError):
            return None


def compare(left, right, cases, timeout=10):
    if not cases or not 0 < timeout <= 120:
        raise ValueError('nonempty cases and timeout in (0,120] required')
    ids = set(); rows = []
    for case in cases:
        cid = case['id']
        if not isinstance(cid, str) or not cid or cid in ids or not isinstance(case['args'], list) or not isinstance(case.get('kwargs', {}), dict):
            raise ValueError('invalid case')
        ids.add(cid)
        a, b = run(left, case, timeout), run(right, case, timeout)
        status = 'unknown' if a is None or b is None else ('match' if all(a[k] == b[k] for k in ('result_sha256','effects_sha256')) else 'different')
        rows.append(dict(id=cid, status=status, left=a, right=b))
    return dict(schema='gitev.side-effects.v1', cases=rows, observed_match=all(r['status']=='match' for r in rows), suite_sha256=digest(cases), coverage=['cwd_tree_final_state','python_environment','python_stdout','python_stderr'], behavioral_verified=False, execution_authorized=False, publication_authorized=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--child'); p.add_argument('--left'); p.add_argument('--right'); p.add_argument('--cases'); p.add_argument('--timeout', type=float, default=10); p.add_argument('--trusted-local', action='store_true')
    p.add_argument('--source-root', type=Path, help=argparse.SUPPRESS)
    a = p.parse_args(argv)
    if a.child:
        print(json.dumps(observe(a.child, json.load(sys.stdin), Path.cwd(), source_root=a.source_root)))
        return
    if not all((a.trusted_local,a.left,a.right,a.cases)):
        p.error('explicit --trusted-local, --left, --right and --cases required')
    with open(a.cases) as f:
        print(json.dumps(compare(a.left,a.right,json.load(f),a.timeout),indent=2))

if __name__ == '__main__': main()
