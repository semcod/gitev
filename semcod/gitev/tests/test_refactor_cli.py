import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from gitev.refactor_cli import run

class Assessment(unittest.TestCase):
    def test_assessment(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); root=base/'workspace'; a=root/'org/a'; b=root/'org/b'
            for p in (a,b):
                p.mkdir(parents=True); (p/'core.py').write_text('def f(): return 1\n')
            with patch('gitev.sensors.snapshot',return_value={'probes':{'syntax':{'status':'pass'}}}) as probe:
                r=run(root,a,b,base/'out','test@sha256:'+'a'*64)
            self.assertEqual(probe.call_count,2)
            self.assertFalse(r['execution_authorized']); self.assertEqual(r['decision'],'not_invoked_distinct_projects')
            self.assertTrue((base/'out/events.jsonl').exists())
    def test_reject_same_project(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'org/a'; a.mkdir(parents=True)
            with self.assertRaises(ValueError): run(root,a,a,root.parent/'out','invalid')
