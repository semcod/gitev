import subprocess
from types import SimpleNamespace
import pytest
from gitev.parallel_strategy import run as strategies
from gitev.dynamic_qualification import run

@pytest.mark.parametrize('mode,winner',[('pass','deterministic'),('different',None),('missing',None),('fail',None)])
def test_qualification(tmp_path,mode,winner):
    repo=tmp_path/'repo'; repo.mkdir()
    def git(*args): subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
    git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
    (repo/'client.py').write_text('from old.core import parse\n'); git('add','.'); git('commit','-m','baseline')
    out=tmp_path/'session'; suite=tmp_path/'suite'; suite.mkdir(); (suite/'test_demo.py').write_text('# independent fixture\n')
    strategies({'semcod/demo':str(repo)},out,'semcod/demo','client.py','old.core','new.core',b'from new.core import parse\n')
    calls=[]
    def runner(cmd,**kw):
        calls.append(cmd); assert '--network=none' in cmd and '--read-only' in cmd
        if mode=='missing': raise FileNotFoundError()
        name='test_other' if mode=='different' and len(calls)==2 else 'test_demo'
        return SimpleNamespace(returncode=1 if mode=='fail' and len(calls)==2 else 0,stdout='',stderr=f'{name} (test_demo.T) ... ok\nRan 1 test in 0.001s\nOK\n')
    r=run(out,suite,'python@sha256:'+'a'*64,{'semcod/demo':'.'},runner)
    assert r['winner']==winner and not r['behavioral_verified'] and r['runner_injected']
    assert len(calls)==2
