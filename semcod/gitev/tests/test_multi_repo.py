import tempfile
import unittest
from pathlib import Path
from gitev.multi_repo import prepare, rollback

class MultiRepoTest(unittest.TestCase):
    def test_restore_three_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); projects={}
            for name in ('a','b','c'):
                p=root/name; p.mkdir(); (p/'core.py').write_text(name); projects['org/'+name]=p
            out=root/'session'; prepare(projects,out)
            for key in projects: (out/'candidate'/key/'core.py').write_text('changed')
            rollback(out)
            for key,p in projects.items():
                self.assertEqual((out/'candidate'/key/'core.py').read_text(),p.name)
                self.assertEqual((out/'failed-candidate'/key/'core.py').read_text(),'changed')
                self.assertEqual((p/'core.py').read_text(),p.name)
    def test_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'a').mkdir()
            with self.assertRaises(ValueError): prepare({'org/a':p,'org/b':p/'a'},p/'out')
    def test_baseline_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'a').mkdir(); (p/'b').mkdir(); out=p/'out'
            prepare({'org/a':p/'a','org/b':p/'b'},out)
            (out/'baseline/org/a/new').write_text('drift')
            with self.assertRaises(RuntimeError): rollback(out)
