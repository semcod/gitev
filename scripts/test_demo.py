import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

def test_prepare(tmp_path):
    out=tmp_path/'demo'
    cmd=[sys.executable,str(ROOT/'scripts/demo.py'),'--out',str(out),'--image','fixture@sha256:'+'a'*64,'--prepare-only']
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/p) for p in ('semcod/gitev','semcod/uriops')))
    subprocess.run(cmd,env=env,check=True,capture_output=True)
    plan=json.loads((out/'plan.json').read_text())
    assert any(s['operation']=='refactor.rewrite_import' for s in plan['steps'])
    assert not (out/'secure').exists()
    assert not (out/'session').exists()
    assert subprocess.run(cmd,env=env,capture_output=True).returncode!=0

def test_invalid_image_rejected_before_mkdir(tmp_path):
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(ROOT/p) for p in ('semcod/gitev','semcod/uriops')))
    for bad in ('python:latest', '-bad@sha256:'+'a'*64, ''):
        out=tmp_path/('bad-'+str(len(bad)))
        p=subprocess.run([sys.executable,str(ROOT/'scripts/demo.py'),'--out',str(out),'--image',bad,'--prepare-only'],env=env,capture_output=True,text=True)
        assert p.returncode==2 and not out.exists()

def test_demo_approve_execute_and_export(tmp_path, monkeypatch):
    for p in (ROOT/'scripts', ROOT/'semcod/gitev', ROOT/'semcod/uriops'):
        monkeypatch.syspath_prepend(str(p))
    import demo as demo_mod
    from gitev.historical_replay import Recorder
    out=tmp_path/'demo-run'
    image='fixture@sha256:'+'a'*64
    def fake_execute_granted(plan, projects, session_out, img, suite, roots, **kwargs):
        assert img==image and kwargs['engine']=='docker'
        session_out=Path(session_out)
        (session_out/'baseline').mkdir(parents=True); (session_out/'candidate').mkdir()
        (session_out/'events.jsonl').write_text(json.dumps({'panel':'logs','trace_id':'refactor-001','message':'PASS','timestamp':1.0})+'\n')
        Recorder(session_out).capture('complete')
        return {'status':'sandbox_candidate','publication_authorized':False}
    with patch.object(demo_mod, 'probe', return_value={'ready':True}), \
         patch('builtins.input', return_value='APPROVE'), \
         patch.object(demo_mod, 'execute_granted', side_effect=fake_execute_granted):
        rc=demo_mod.main(['--out',str(out),'--image',image,'--engine','docker'])
    assert rc==0
    report=json.loads((out/'demo-report.json').read_text())
    assert report['execution']['status']=='sandbox_candidate'
    assert report['originals_preserved'] is True
    assert report['export']=='complete'
    assert (out/'export/index.html').is_file()
    assert (out/'secure/trust.json').is_file()
    assert (out/'secure/grant.json').is_file()
