import subprocess
from gitev.parallel_strategy import run

def test_worktree_variants(tmp_path):
    repo=tmp_path/'repo'; repo.mkdir()
    def git(*args): subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
    git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
    source=b'from old.core import parse\n'; expected=b'from new.core import parse\n'
    (repo/'client.py').write_bytes(source); git('add','.'); git('commit','-m','baseline')
    out=tmp_path/'session'
    r=run({'semcod/demo':str(repo)},out,'semcod/demo','client.py','old.core','new.core',expected)
    assert [x['status'] for x in r['rows']]==['pass']+['unavailable']*4
    assert (out/'deterministic/semcod/demo/client.py').read_bytes()==expected
    assert (repo/'client.py').read_bytes()==source
    assert not r['publication_authorized']
    from gitev.candidate_selection import select
    assert select(r)['winner']=='deterministic'
