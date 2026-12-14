import sqlite3
from gitev import symbols
from gitev.ast_cache import SymbolCache
from gitev.benchmark import benchmark
import subprocess

def test_persistent(tmp_path):
    path=tmp_path/'cache.db'
    source='def f():\n    return 1\n'
    with sqlite3.connect(path) as db:
        c=SymbolCache(db)
        assert c(source)==symbols(source)
        assert c(source)==symbols(source)
        assert (c.hits,c.misses)==(1,1)
        c.flush()
    with sqlite3.connect(path) as db:
        c=SymbolCache(db)
        assert c(source)==symbols(source)
        assert (c.hits,c.misses)==(1,0)
        assert c('def f():\n    return 2\n')!=symbols(source)

def test_cross_repo(tmp_path):
    for name in ('a','b'):
        repo=tmp_path/'org'/name; repo.mkdir(parents=True)
        def git(*args):
            subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True)
        git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
        (repo/'core.py').write_text('def f():\n    return 1\n'); git('add','.'); git('commit','-m','initial')
    result=benchmark(tmp_path,'org',cache=tmp_path/'cache.db')
    assert not result['errors']
    assert sum(x['cache']['ast_hits'] for x in result['inventory'])==1
    assert sum(x['cache']['ast_misses'] for x in result['inventory'])==1
