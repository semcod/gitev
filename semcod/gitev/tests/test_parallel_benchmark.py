import subprocess
from pathlib import Path
from gitev.benchmark import benchmark
import pytest

def test_parallel(tmp_path):
    for name in ('a','b','c'):
        repo=tmp_path/'semcod'/name; repo.mkdir(parents=True)
        def git(*args):
            subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
        git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
        for i in range(3):
            (repo/'core.py').write_text(f'def f():\n    return {i}\n'); git('add','.'); git('commit','-m',str(i))
    expected=benchmark(tmp_path,'semcod')
    assert benchmark(tmp_path,'semcod',workers=3)==expected
    db=tmp_path/'cache.sqlite'
    cold=benchmark(tmp_path,'semcod',cache=db,workers=3)
    warm=benchmark(tmp_path,'semcod',cache=db,workers=3)
    assert not cold['errors'] and not warm['errors']
    assert sum(x['cache']['misses'] for x in cold['inventory'])==9
    assert sum(x['cache']['hits'] for x in warm['inventory'])==9
    for report in (cold,warm):
        for item in report['inventory']: item['cache']={}
        assert report==expected
    with pytest.raises(ValueError): benchmark(tmp_path,'semcod',workers=0)
