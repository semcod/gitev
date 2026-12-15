import json
from pathlib import Path
from types import SimpleNamespace
from demo_autonomous import run


def test_blocked(tmp_path):
    calls=[]
    def runner(args):
        calls.append(args)
        return SimpleNamespace(returncode=1)
    r=run(tmp_path/'run','image',runner=runner)
    assert len(calls)==2 and r['stages']['demo']=='not_run' and r['status']=='blocked'


def test_success(tmp_path):
    def runner(args):
        out=Path(args[args.index('--out')+1]); script=Path(args[1]).name
        if script=='demo.py':
            out.mkdir(); (out/'demo-report.json').write_text(json.dumps(dict(originals_preserved=True,export='complete',execution={'status':'sandbox_candidate'})))
        else: out.write_text(json.dumps({'status':'smoke_pass' if script.startswith('podman') else 'review_only'}))
        return SimpleNamespace(returncode=0)
    r=run(tmp_path/'run','image',runner=runner)
    assert r['status']=='deterministic_demo_review_only' and not r['production_ready'] and not r['model_repair_e2e']
