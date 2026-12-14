import subprocess
import pytest
from gitev.mesh_analysis import plan, execute, aggregate

def test_mesh(tmp_path):
    repo=tmp_path/'org'/'repo'; repo.mkdir(parents=True)
    def git(*args): subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
    git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
    (repo/'a.py').write_text('def a(): return 1\n'); git('add','.'); git('commit','-m','initial')
    jobs=plan(tmp_path,'org'); r=execute(tmp_path,jobs[0]); assert aggregate(jobs,[r,r])['status']=='collected'
    assert aggregate(jobs,[])['status']=='incomplete'
    with pytest.raises(ValueError): aggregate(jobs,[dict(r,commit='bad')])
    (repo/'a.py').write_text('def a(): return 2\n'); git('commit','-am','change')
    with pytest.raises(ValueError): execute(tmp_path,jobs[0])
