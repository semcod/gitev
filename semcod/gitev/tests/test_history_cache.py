import tempfile, subprocess, unittest
from pathlib import Path
from gitev.history_cache import cached_scan
from gitev import scan

class CacheTest(unittest.TestCase):
    def test_incremental_and_rewritten_history(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d)/'repo'; repo.mkdir(); db=Path(d)/'cache.sqlite'
            def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE)
            git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
            def commit(n):
                (repo/'a.py').write_text(f'def f():\n    return {n}\n'); git('add','.'); git('commit','-m',str(n))
            commit(1)
            self.assertEqual(cached_scan(repo,db)[1]['misses'],1)
            self.assertEqual(cached_scan(repo,db)[1]['hits'],1)
            commit(2)
            rows,stats=cached_scan(repo,db); self.assertEqual(stats['misses'],1); self.assertEqual(rows,list(scan(repo)))
            git('reset','--hard','HEAD~1'); commit(3)
            rows,stats=cached_scan(repo,db); self.assertEqual(stats['unreachable_cached'],1); self.assertEqual(rows,list(scan(repo)))
