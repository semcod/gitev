"""Run native preflights before the authorized deterministic demonstration."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def run(out, image, port=11434, gif=False, runner=subprocess.run):
    out = Path(out).resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    scripts = Path(__file__).resolve().parent
    report = dict(schema='gitev.autonomous-demo.v1', status='blocked', stages={}, production_ready=False, publication_authorized=False, model_repair_e2e=False, urtlog_verified=False, lockerless_verified=False)
    for name, script, args, expected in [
        ('podman','podman_qualify.py',['--image',image],'smoke_pass'),
        ('ollama','ollama_qualify.py',['--port',str(port)],'review_only')]:
        path = out/(name+'.json')
        try:
            result = runner([sys.executable,str(scripts/script),*args,'--out',str(path)])
            data = json.loads(path.read_text())
            ok = result.returncode == 0 and data.get('status') == expected
        except (OSError, ValueError, subprocess.SubprocessError):
            ok = False
        report['stages'][name] = 'pass' if ok else 'blocked'
    if all(v=='pass' for v in report['stages'].values()):
        try:
            result = runner([sys.executable,str(scripts/'demo.py'),'--out',str(out/'demo'),'--image',image,'--engine','podman',*(['--gif'] if gif else [])])
            data = json.loads((out/'demo/demo-report.json').read_text())
            ok = result.returncode == 0 and data.get('originals_preserved') is True and data.get('export')=='complete' and data.get('execution',{}).get('status')=='sandbox_candidate'
        except (OSError, ValueError, subprocess.SubprocessError):
            ok = False
        report['stages']['demo'] = 'pass' if ok else 'blocked'
        if ok: report['status']='deterministic_demo_review_only'
    else:
        report['stages']['demo']='not_run'
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True); p.add_argument('--image',required=True); p.add_argument('--port',type=int,default=11434); p.add_argument('--gif',action='store_true')
    a=p.parse_args(); r=run(a.out,a.image,a.port,a.gif); print(json.dumps(r,indent=2)); return 0 if r['status']=='deterministic_demo_review_only' else 1

if __name__=='__main__': raise SystemExit(main())
