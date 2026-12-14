"""Run independent behavioral probes on copied worktree variants; never publish."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from .container_runtime import execute
from .candidate_selection import select
from .worktrees import inspect
from .four_state import inventory, EXCLUDED


def run(out, suite, image, roots, runner=None, engine="docker"):
    out, suite = Path(out).resolve(strict=True), Path(suite).resolve(strict=True)
    if not suite.is_dir() or suite.is_relative_to(out) or out.is_relative_to(suite):
        raise ValueError('independent suite required')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./:-]*@sha256:[0-9a-f]{64}', image):
        raise ValueError('pinned image required')
    raw = (out/'strategy-report.json').read_bytes(); report = json.loads(raw)
    selection = select(report)
    if inspect(out) != report['worktrees']: raise ValueError('worktree drift')
    projects = set(report['worktrees']['baseline'])
    if set(roots) != projects: raise ValueError('explicit roots required')
    for key, rel in roots.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*',key) or not re.fullmatch(r'\.|[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*',rel): raise ValueError('invalid root')
    variants = ['baseline'] + [r['strategy'] for r in selection['ranking']]
    def capture():
        return {v: {k: inventory(out/v/k) for k in sorted(projects)} for v in variants}
    initial = capture(); suite_hash = inventory(suite); results = {}
    with tempfile.TemporaryDirectory(prefix='gitev-qualify-') as tmp:
        tmp = Path(tmp); trusted = tmp/'suite'
        shutil.copytree(suite,trusted,ignore=shutil.ignore_patterns(*EXCLUDED),symlinks=True)
        if inventory(trusted)!=suite_hash: raise ValueError('suite drift')
        for variant in variants:
            base = tmp/variant
            for key in sorted(projects):
                dest=base/key
                shutil.copytree(out/variant/key,dest,ignore=shutil.ignore_patterns(*EXCLUDED),symlinks=True)
                if inventory(dest)!=initial[variant][key] or not (dest/roots[key]).is_dir(): raise ValueError('snapshot mismatch')
            paths=':'.join('/workspace/'+k+'/'+roots[k] for k in sorted(projects))
            cmd=['docker','run','--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=128','--memory=512m','--cpus=1','--user=65534:65534','--tmpfs=/tmp:rw,noexec,nosuid,size=64m','--mount',f'type=bind,src={base},dst=/workspace,readonly','--mount',f'type=bind,src={trusted},dst=/suite,readonly','-w','/suite','-e','PYTHONDONTWRITEBYTECODE=1','-e','PYTHONPATH='+paths,'--entrypoint','python',image,'-m','unittest','discover','-s','/suite','-v']
            try:
                p=(runner or (lambda cmd, **kw: execute(cmd, engine=engine, **kw)))(cmd,capture_output=True,text=True,timeout=90)
                log=p.stdout+'\n'+p.stderr
                ids=re.findall(r'^(.+?) \.\.\. ok\s*$',log,re.M)
                counts=re.findall(r'^Ran (\d+) tests? in ',log,re.M)
                count=int(counts[-1]) if counts else 0
                status='pass' if p.returncode==0 and count and count==len(ids)==len(set(ids)) else 'unavailable' if p.returncode in (125,126,127) or not count else 'fail'
            except (OSError,subprocess.TimeoutExpired) as exc:
                log=type(exc).__name__; ids=[]; status='unavailable'
            results[variant]={'status':status,'tests':sorted(ids),'log_sha256':hashlib.sha256(log.encode()).hexdigest()}
    if capture()!=initial or inventory(suite)!=suite_hash or inspect(out)!=report['worktrees'] or (out/'strategy-report.json').read_bytes()!=raw: raise ValueError('workspace drift')
    baseline=results['baseline']; eligible=[v for v in variants[1:] if baseline['status']=='pass' and results[v]['status']=='pass' and results[v]['tests']==baseline['tests']]
    result=dict(results=results,winner=eligible[0] if eligible else None,runner_injected=runner is not None,behavioral_verified=False,execution_authorized=False,publication_authorized=False,image=image,snapshot_sha256=hashlib.sha256(json.dumps(initial,sort_keys=True).encode()).hexdigest(),suite_sha256=hashlib.sha256(json.dumps(suite_hash,sort_keys=True).encode()).hexdigest())
    (out/'dynamic-qualification.json').write_text(json.dumps(result,indent=2)); return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('out','suite','image','roots'): p.add_argument('--'+k,required=True)
    p.add_argument("--engine", choices=["docker","podman"], default="docker")
    a=p.parse_args(); r=run(a.out,a.suite,a.image,json.loads(Path(a.roots).read_text()),engine=a.engine); print(json.dumps(r,indent=2)); return 0 if r['winner'] else 1
