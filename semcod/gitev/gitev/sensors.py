"""Read-only Docker probes, baseline comparison and bounded diagnostic context."""
import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

PROBES = {
    'syntax': ('python', '-c', 'import ast,pathlib; [ast.parse(p.read_bytes(),filename=str(p)) for p in pathlib.Path(".").rglob("*.py") if not any(x.startswith(".") for x in p.parts)]'),
    'unit': ('python', '-m', 'unittest', 'discover', '-s', 'tests', '-v'),
}

def snapshot(root, image, phase, emit=print, runner=subprocess.run):
    root = Path(root).resolve(strict=True)
    if not root.is_dir() or not re.fullmatch(r'[^\s]+@sha256:[0-9a-f]{64}', image) or image.startswith('-'):
        raise ValueError('directory and digest-pinned Docker image required')
    results = {}
    for name, args in PROBES.items():
        start = time.monotonic()
        emit({'phase': phase, 'sensor': name, 'event': 'started'})
        cmd = ['docker','run','--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=128','--memory=512m','--cpus=1','--user=65534:65534','--tmpfs=/tmp:rw,noexec,nosuid,size=64m','--mount',f'type=bind,src={root},dst=/workspace,readonly','-w','/workspace','-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint',args[0],image,*args[1:]]
        try:
            p = runner(cmd, capture_output=True, text=True, timeout=90)
            log = (p.stdout + '\n' + p.stderr)[-12000:]
            status = 'pass' if p.returncode == 0 else 'fail'
            if p.returncode in (125,126,127): status = 'unavailable'
            if name == 'unit' and re.search(r'Ran 0 tests', log): status = 'unavailable'
        except (OSError, subprocess.TimeoutExpired) as exc:
            status, log = 'unavailable', type(exc).__name__
        result = {'status':status,'log':log,'duration_ms':round((time.monotonic()-start)*1000),'log_sha256':hashlib.sha256(log.encode()).hexdigest()}
        results[name] = result
        emit({'phase':phase,'sensor':name,'event':'completed',**result})
    return {'phase':phase,'image':image,'probes':results}

def compare(before, after):
    if before['image'] != after['image']: raise ValueError('environment drift')
    changes = []
    for name in sorted(set(before['probes']) | set(after['probes'])):
        a = before['probes'].get(name, {'status':'unavailable'})
        b = after['probes'].get(name, {'status':'unavailable'})
        x,y = a['status'],b['status']
        kind = 'unknown' if 'unavailable' in (x,y) else 'regression' if (x,y)==('pass','fail') else 'preexisting_failure' if x==y=='fail' else 'recovered' if (x,y)==('fail','pass') else 'stable'
        changes.append({'sensor':name,'classification':kind,'before':x,'after':y,'diagnostic':b.get('log','')[-4000:] if kind=='regression' else ''})
    return {'changes':changes,'llm_candidate':any(c['classification']=='regression' for c in changes) and not any(c['classification']=='unknown' for c in changes),'authorized':False}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--before',required=True); p.add_argument('--after',required=True); p.add_argument('--image',required=True); p.add_argument('--out',required=True); a=p.parse_args()
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    def emit(event): print(json.dumps(event,ensure_ascii=False),flush=True)
    before=snapshot(a.before,a.image,'before',emit); after=snapshot(a.after,a.image,'after',emit)
    for name,value in [('before',before),('after',after),('diff',compare(before,after))]:
        (out/(name+'.json')).write_text(json.dumps(value,indent=2),encoding='utf-8')

if __name__=='__main__': main()
