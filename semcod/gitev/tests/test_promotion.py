import subprocess
from types import SimpleNamespace
import pytest
from gitev.parallel_strategy import run as strategies
from gitev.dynamic_qualification import run
from gitev.promotion import export

@pytest.mark.parametrize('drift',[False,True])
def test_export(tmp_path,drift):
    repo=tmp_path/'repo'; repo.mkdir()
    def git(*args): subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
    git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
    source='from old.core import parse\n'; (repo/'client.py').write_text(source); git('add','.'); git('commit','-m','baseline')
    out=tmp_path/'session'; suite=tmp_path/'suite'; suite.mkdir(); (suite/'test_demo.py').write_text('# fixture\n')
    strategies({'semcod/demo':str(repo)},out,'semcod/demo','client.py','old.core','new.core',b'from new.core import parse\n')
    run(out,suite,'python@sha256:'+'a'*64,{'semcod/demo':'.'},lambda *a,**kw: SimpleNamespace(returncode=0,stdout='',stderr='test_demo (test_demo.T) ... ok\nRan 1 test in 0.001s\nOK\n'))
    dest=tmp_path/'export'
    if drift:
        (out/'deterministic/semcod/demo/client.py').write_text('from bad.core import parse\n')
        with pytest.raises(ValueError,match='snapshot drift'): export(out,dest)
        assert not dest.exists()
    else:
        result=export(out,dest); assert result['status']=='review_only' and not result['publication_authorized']
        git('apply','--check',str(dest/'semcod/demo/candidate.patch'))
        assert (repo/'client.py').read_text()==source
