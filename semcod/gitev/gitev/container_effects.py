"""Advisory differential effects using separate restricted containers."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from . import container_runtime
from .logic_bridge import digest


def compare(left, right, cases, *, left_root, right_root, image, engine='docker', timeout=30,
            runner=None, require_local_source=False):
    if not re.fullmatch(r'[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}', image):
        raise ValueError('digest-pinned image required')
    if not isinstance(cases, list) or not cases or len(cases)>100 or not 0 < timeout <=120:
        raise ValueError('invalid case budget or timeout')
    ids=set()
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get('id'),str) or not case['id'] or case['id'] in ids or not isinstance(case.get('args'),list) or not isinstance(case.get('kwargs',{}),dict):
            raise ValueError('invalid case')
        ids.add(case['id'])
    roots=[Path(p).resolve(strict=True) for p in (left_root,right_root)]
    if require_local_source and roots[0] == roots[1]:
        raise ValueError('baseline and candidate import roots must be different')
    package=Path(__file__).resolve().parent
    for p in [*roots,package]:
        if not p.is_dir() or any(c in str(p) for c in ':,\n'):
            raise ValueError('invalid mount path')
    if runner is None and not container_runtime.probe(engine)['ready']:
        raise RuntimeError('container engine unavailable')
    user = '65534:65534'
    child_options = []
    digest_fields = ['result_sha256', 'effects_sha256']
    if require_local_source:
        # A GitEv stage has private permissions. The source mounts remain read-only.
        if os.name == 'posix' and os.getuid():
            user = f'{os.getuid()}:{os.getgid()}'
        child_options = ['--source-root', '/src']
        digest_fields.append('source_sha256')

    def run(ref, root, case):
        cmd = [
            'docker', 'run', '--rm', '-i', '--pull=never', '--network=none', '--read-only',
            '--cap-drop=ALL', '--security-opt=no-new-privileges', f'--user={user}',
            '--cpus=1', '--memory=512m', '--pids-limit=128',
            '--tmpfs', '/work:rw,noexec,nosuid,nodev,size=64m,mode=1777', '--workdir=/work',
            '-v', f'{root}:/src:ro', '-v', f'{package}:/probe/_gitev_probe:ro',
            '-e', 'PYTHONPATH=/probe:/src', '-e', 'PYTHONDONTWRITEBYTECODE=1',
            '--entrypoint', 'python', image, '-m', '_gitev_probe.side_effects', '--child', ref,
            *child_options,
        ]
        try:
            p=container_runtime.execute(cmd,engine=engine,runner=runner,input=json.dumps(case),text=True,capture_output=True,timeout=timeout,check=True)
            r=json.loads(p.stdout)
            if not all(isinstance(r.get(k),str) and re.fullmatch('[a-f0-9]{64}',r[k]) for k in digest_fields): return None
            return r
        except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
            return None
    rows=[]
    for case in cases:
        a,b=run(left,roots[0],case),run(right,roots[1],case)
        status='unknown' if a is None or b is None else ('match' if all(a[k]==b[k] for k in ('result_sha256','effects_sha256')) else 'different')
        rows.append(dict(id=case['id'],status=status,left=a,right=b))
    return dict(schema='gitev.container-effects.v1',engine=engine,image=image,cases=rows,suite_sha256=digest(cases),observed_match=all(r['status']=='match' for r in rows),behavioral_verified=False,execution_authorized=False,publication_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('left','right','left-root','right-root','image','cases'): p.add_argument('--'+key,required=True)
    p.add_argument('--engine',choices=['docker','podman'],default='docker'); p.add_argument('--timeout',type=float,default=30)
    a=p.parse_args()
    print(json.dumps(compare(a.left,a.right,json.loads(Path(a.cases).read_text()),left_root=a.left_root,right_root=a.right_root,image=a.image,engine=a.engine,timeout=a.timeout),indent=2))
