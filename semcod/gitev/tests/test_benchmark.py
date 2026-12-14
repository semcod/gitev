import os
import tempfile
import unittest
from pathlib import Path
import subprocess
from gitev.benchmark import benchmark

class BenchmarkTest(unittest.TestCase):
    def test_real_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); repo=root/'semcod'/'sample'; repo.mkdir(parents=True)
            def git(*args,env=None):
                subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True,env=env)
            git('init'); git('config','user.email','test@example.org'); git('config','user.name','Test')
            for i, date in enumerate(['2025-01-01','2025-02-01','2025-03-01','2025-04-01','2025-04-02','2025-04-03']):
                (repo/'core.py').write_text(f'def parse():\n    return {i}\n')
                git('add','.'); git('commit','-m',str(i),env={**os.environ,'GIT_AUTHOR_DATE':date+'T12:00:00Z','GIT_COMMITTER_DATE':date+'T12:00:00Z'})
            r=benchmark(root,'semcod',30)
            self.assertEqual(r['commits'],6)
            row=next(x for x in r['hotspots'] if x['entity']=='semcod/sample/core.py::parse')
            self.assertEqual(row['recent_changes'],3)
            self.assertEqual(row['previous_changes'],1)
            self.assertEqual(row['acceleration_ratio'],3)
            self.assertFalse(row['extraction_qualified'])
            self.assertTrue(r['local_history_nonshallow'])
    def test_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'semcod').mkdir()
            self.assertFalse(benchmark(tmp,'semcod')['local_history_nonshallow'])
