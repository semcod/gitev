"""Collect qualification evidence without granting production authorization."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def run(out, image, port=11434, timeout=300, regression=False, demo=False):
    out = Path(out).resolve()
    if timeout <= 0 or not 1 <= port <= 65535 or out.is_relative_to(ROOT):
        raise ValueError('invalid timeout, port or output inside workspace')
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(ROOT / p) for p in ('scripts', 'semcod/gitev', 'semcod/uriops')), PYTHONDONTWRITEBYTECODE='1')
    stages = {}
    def stage(name, args):
        log = out / (name + '.txt')
        result = {'status': 'blocked'}
        with log.open('x') as stream:
            try:
                with subprocess.Popen([sys.executable, *args], cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True) as proc:
                    try:
                        result['exit_code'] = proc.wait(timeout=timeout)
                        result['status'] = 'review_only' if proc.returncode == 0 else 'blocked'
                    except (subprocess.TimeoutExpired, KeyboardInterrupt):
                        try: os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError: pass
                        proc.wait()
                        result['status'] = 'interrupted'
                        if sys.exc_info()[0] is KeyboardInterrupt: raise
            except OSError as exc:
                result['error_type'] = type(exc).__name__
        stages[name] = result
    stage('isolation', ['scripts/isolation_probe.py'])
    stage('supply', ['scripts/python_supply.py','--out',str(out/'supply.json')])
    stage('native', ['scripts/native_qualify.py','--out',str(out/'native'),'--image',image,'--port',str(port),'--timeout',str(timeout), *(['--demo'] if demo else [])])
    if regression:
        stage('regression',['scripts/qualify.py','--out',str(out/'regression'),'--timeout',str(timeout)])
        stage('deployment_tests',['-m','pytest','-q','scripts'])
    else:
        stages['regression'] = {'status':'not_run'}
    paths = [out / n for n in ('isolation.txt','supply.txt','supply.json','native.txt','native/report.json','native/podman.json','native/ollama.json','regression.txt','regression/report.json','deployment_tests.txt')]
    artifacts = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file() and not p.is_symlink()}
    report = {'schema':'gitev.production-qualification.v1','status':'blocked','production_ready':False,'publication_authorized':False,'authenticated_evidence':False,'stages':stages,'artifact_sha256':artifacts,'blockers':['native_service_isolation_unverified','lockerless_unverified','urtlog_unverified','cve_and_license_unverified','authenticated_release_evidence_unverified','model_repair_e2e_unverified']}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True); p.add_argument('--image',required=True); p.add_argument('--port',type=int,default=11434); p.add_argument('--timeout',type=int,default=300); p.add_argument('--regression',action='store_true'); p.add_argument('--demo',action='store_true')
    a=p.parse_args(); print(json.dumps(run(a.out,a.image,a.port,a.timeout,a.regression,a.demo),indent=2)); return 1

if __name__=='__main__': raise SystemExit(main())
