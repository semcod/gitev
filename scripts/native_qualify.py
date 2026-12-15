"""Collect local qualification reports; never authorize production."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import os

ROOT = Path(__file__).resolve().parents[1]

def run(out, image, port=11434, timeout=300, demo=False, runner=subprocess.run):
    out = Path(out).resolve()
    if timeout <= 0 or not 1 <= port <= 65535:
        raise ValueError('invalid timeout or port')
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(ROOT / p) for p in ('semcod/gitev','semcod/uriops')))
    checks = {}
    def stage(name, args, expected=None, report=None):
        log = out / (name + '.txt')
        result = {'status':'blocked'}
        with log.open('w') as stream:
            try:
                proc = runner([sys.executable,*args], cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout)
                result['exit_code'] = proc.returncode
                if report is not None:
                    raw = report.read_bytes()
                    result['report_sha256'] = hashlib.sha256(raw).hexdigest()
                    data = json.loads(raw)
                    result['status'] = 'pass' if proc.returncode == 0 and data.get('status') == expected else 'blocked'
                else:
                    result['status'] = 'pass' if proc.returncode == 0 else 'blocked'
            except (OSError, ValueError, subprocess.SubprocessError, AttributeError) as exc:
                result['error_type'] = type(exc).__name__
        checks[name] = result
    stage('pip_check',['-m','pip','check'])
    for name, args, expected in [('podman',['--image',image],'smoke_pass'),('ollama',['--port',str(port)],'review_only')]:
        path = out / (name+'.json')
        stage(name,[str(ROOT/'scripts'/ (name+'_qualify.py')),*args,'--out',str(path)],expected,path)
    checks['urtlog'] = {'status':'unverified','sdk_present':importlib.util.find_spec('urtlog') is not None}
    checks['lockerless'] = {'status':'unverified'}
    checks['demo'] = {'status':'not_run'}
    if demo and all(checks[k]['status']=='pass' for k in ('pip_check','podman','ollama')):
        path = out/'autonomous'
        stage('demo',[str(ROOT/'scripts/demo_autonomous.py'),'--image',image,'--port',str(port),'--out',str(path),'--gif'],'deterministic_demo_review_only',path/'report.json')
    report = {'schema':'gitev.native-qualification.v1','checks':checks,'production_ready':False,'publication_authorized':False,'authenticated_evidence':False,'status':'review_only' if checks['demo']['status']=='pass' else 'blocked'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True); p.add_argument('--image',required=True); p.add_argument('--port',type=int,default=11434); p.add_argument('--timeout',type=int,default=300); p.add_argument('--demo',action='store_true')
    a=p.parse_args(); r=run(a.out,a.image,a.port,a.timeout,a.demo); print(json.dumps(r,indent=2)); return 0 if r['status']=='review_only' else 1

if __name__=='__main__': raise SystemExit(main())
