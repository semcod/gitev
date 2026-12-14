#!/usr/bin/env python3
"""Run local qualification with explicit blockers and independent logs."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--timeout', type=int, default=180)
    a = p.parse_args()
    if a.timeout <= 0:
        p.error('timeout must be positive')
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(ROOT / x) for x in ('semcod/gitev','semcod/uriops')), PYTHONDONTWRITEBYTECODE='1')
    checks = {}
    def run(name, cmd, cwd):
        with (out / (name + '.txt')).open('w') as log:
            try:
                rc = subprocess.run(cmd, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=a.timeout).returncode
                checks[name] = {'status': 'PASS' if rc == 0 else 'FAIL', 'exit_code': rc}
            except subprocess.TimeoutExpired:
                checks[name] = {'status':'TIMEOUT'}
            except OSError as exc:
                checks[name] = {'status':'BLOCKED','reason':str(exc)}
    for name in ('podman','docker','ollama','nvidia-smi'):
        checks[name] = {'status':'UNVERIFIED' if shutil.which(name) else 'BLOCKED', 'cli_present':bool(shutil.which(name))}
    run('gitev', [sys.executable,'-m','pytest','-q','tests','--ignore=tests/test_recipe_e2e.py'], ROOT/'semcod/gitev')
    run('recipe_e2e_fixture', [sys.executable,'-m','pytest','-q','tests/test_recipe_e2e.py'], ROOT/'semcod/gitev')
    run('uriops', [sys.executable,'-m','pytest','-q','tests'], ROOT/'semcod/uriops')
    run('refactoring', [sys.executable,'-m','unittest','discover','-s','tests'], ROOT/'wellmanifest/refactoring')
    report = {'checks':checks,'production_ready':False,'publication_authorized':False,'native_inference_verified':False,'native_container_verified':False}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return 0 if all(checks[k]['status']=='PASS' for k in ('gitev','recipe_e2e_fixture','uriops','refactoring')) else 1

if __name__ == '__main__':
    raise SystemExit(main())
