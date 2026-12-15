"""Compare a trusted cross-repository unittest suite in two Docker environments."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from .container_runtime import execute
from .four_state import inventory
from .live import Events
from .sensors import compare


def run(out, image, suite, roots, runner=None, engine="docker"):
    out = Path(out).resolve(strict=True)
    suite = Path(suite).resolve(strict=True)
    if not suite.is_dir() or suite.is_relative_to(out) or out.is_relative_to(suite):
        raise ValueError('independent trusted suite directory required')
    if not re.fullmatch(r'[^\s,]+@sha256:[0-9a-f]{64}', image) or image.startswith('-'):
        raise ValueError('digest-pinned image required')
    manifest = json.loads((out/'multi-manifest.json').read_text())
    if not manifest or set(roots) != set(manifest):
        raise ValueError('explicit import roots for every project required')
    for key, rel in roots.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+', key) or any(x in ('.','..') for x in key.split('/')):
            raise ValueError('invalid project')
        if not isinstance(rel,str) or not re.fullmatch(r'\.|[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*',rel):
            raise ValueError('invalid import root')
    def capture():
        result = {'suite':inventory(suite)}
        for phase in ('baseline','candidate'):
            base=out/phase
            if base.is_symlink() or not base.is_dir(): raise ValueError('invalid phase root')
            for key in sorted(manifest):
                p=base/key
                if p.resolve()!=p or not p.is_dir() or not (p/roots[key]).is_dir(): raise ValueError('invalid project root')
                result[phase+'/'+key]=inventory(p)
                if phase=='baseline' and result[phase+'/'+key]!=manifest[key]['files']: raise RuntimeError('baseline drift')
            if inventory(base)!={key+'/'+f:h for key in manifest for f,h in result[phase+'/'+key].items()}: raise ValueError('unexpected workspace files')
        return result
    initial=capture(); events=Events(out/'events.jsonl','refactor-001')
    results={}
    for phase in ('baseline','candidate'):
        if capture()!=initial: raise RuntimeError('workspace drift')
        if any(',' in str(p) for p in (out,suite)): raise ValueError('unsupported mount path')
        paths=':'.join('/workspace/'+k+'/'+roots[k] for k in sorted(roots))
        cmd=['docker','run','--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=128','--memory=512m','--cpus=1','--user=65534:65534','--tmpfs=/tmp:rw,noexec,nosuid,size=64m','--mount',f'type=bind,src={out/phase},dst=/workspace,readonly','--mount',f'type=bind,src={suite},dst=/suite,readonly','-w','/suite','-e','PYTHONDONTWRITEBYTECODE=1','-e','PYTHONPATH='+paths,'--entrypoint','python',image,'-m','unittest','discover','-s','/suite','-v']
        events.emit('logs',phase+' integration started')
        try:
            p=(runner or (lambda cmd, **kw: execute(cmd, engine=engine, **kw)))(cmd,capture_output=True,text=True,timeout=90)
            log=p.stdout+'\n'+p.stderr
            counts=re.findall(r'^Ran (\d+) tests? in ',log,re.M)
            count=int(counts[-1]) if counts else 0
            status='unavailable' if p.returncode in (125,126,127) or not count else 'pass' if p.returncode==0 and not re.search(r'\bskipped[= ]|expected failures|unexpected successes',log) else 'fail'
        except (OSError,subprocess.TimeoutExpired) as exc:
            status,log,count='unavailable',type(exc).__name__,0
        results[phase]={'image':image,'probes':{'integration':{'status':status,'log':log[-4000:],'log_sha256':hashlib.sha256(log.encode()).hexdigest(),'count':count}}}
        events.emit('logs',f'{phase} integration {status}: {count} tests')
    if capture()!=initial: raise RuntimeError('workspace drift during integration')
    diff=compare(results['baseline'],results['candidate'])
    a,b=(results[p]['probes']['integration'] for p in ('baseline','candidate'))
    passed=a['status']==b['status']=='pass' and a['count']==b['count']
    kind='NO_REGRESSION_DETECTED' if passed else 'REGRESSION_DETECTED' if diff['llm_candidate'] else 'EVIDENCE_REQUIRED'
    events.emit('logs','Cross-repository suite: '+('PASS' if passed else 'BLOCKED'),kind=kind)
    report={'results':results,'diff':diff,'suite_passed':passed,'integration_verified':False,'execution_authorized':False,'runner_injected':runner is not None,'snapshot_sha256':hashlib.sha256(json.dumps(initial,sort_keys=True).encode()).hexdigest()}
    (out/'integration-report.json').write_text(json.dumps(report,indent=2))
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('out','image','suite','roots'): p.add_argument('--'+arg,required=True)
    p.add_argument("--engine", choices=["docker","podman"], default="docker")
    a=p.parse_args(argv); report=run(a.out,a.image,a.suite,json.loads(Path(a.roots).read_text()),engine=a.engine)
    print(json.dumps(report,indent=2)); return 0 if report['suite_passed'] else 1

if __name__=='__main__': raise SystemExit(main())
