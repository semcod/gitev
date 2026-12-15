import json
from types import SimpleNamespace
from pathlib import Path
from native_qualify import run

def test_blocked(tmp_path):
    calls=[]
    def runner(cmd, **kwargs):
        calls.append(cmd)
        return SimpleNamespace(returncode=1)
    r=run(tmp_path/'out','example',demo=True,runner=runner)
    assert len(calls)==3 and r['checks']['demo']['status']=='not_run'
    assert not r['production_ready']

def test_review_only(tmp_path):
    def runner(cmd, **kwargs):
        if '--out' in cmd:
            p=Path(cmd[cmd.index('--out')+1])
            if 'demo_autonomous.py' in cmd[1]:
                p.mkdir(); p=p/'report.json'; status='deterministic_demo_review_only'
            else: status='smoke_pass' if 'podman' in cmd[1] else 'review_only'
            p.write_text(json.dumps({'status':status}))
        return SimpleNamespace(returncode=0)
    r=run(tmp_path/'out','example',demo=True,runner=runner)
    assert r['status']=='review_only' and not r['publication_authorized']
    assert r['checks']['urtlog']['status']=='unverified'
