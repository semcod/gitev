import subprocess
import time
from gitev.mesh_analysis import plan
from gitev.mesh_dispatch import dispatch


def test_local_dispatch(tmp_path):
    repo = tmp_path/'org'/'repo'; repo.mkdir(parents=True)
    def git(*args):
        subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
    git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
    (repo/'a.py').write_text('def f():\n    return 1\n')
    git('add','.'); git('commit','-m','initial')
    jobs = plan(tmp_path,'org')
    workers = [dict(id='w',epoch='e',observed_at=int(time.time()),slots=1,busy=0,ram_mb=1024,operations=[jobs[0]['operation']],repositories={'org/repo':jobs[0]['commit']})]
    args = (jobs,workers,'e',{'w':(tmp_path,tmp_path/'tx.db')},'c',{'w':(b'a'*32,b'b'*32)})
    assert dispatch(*args,{})['status']=='incomplete'
    first = dispatch(*args,{'w':['org/repo']})
    assert first['status']=='collected', first
    assert dispatch(*args,{'w':['org/repo']})['receipts']==first['receipts']
