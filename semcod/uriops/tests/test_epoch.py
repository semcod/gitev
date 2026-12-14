import json
import tempfile
import unittest
from pathlib import Path
from uriops.refresh import refresh
from uriops.epoch import validate_epoch

class EpochTests(unittest.TestCase):
    def test_code_change_and_stale_decision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'src'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
            out=Path(d)/'out'; p=repo/'a.py'; p.write_text('x=1')
            a=refresh(root,out); snap=json.loads((out/'current.json').read_text())
            self.assertTrue(validate_epoch(snap,a['revision'],root)['epoch_valid'])
            p.write_text('x=2')
            with self.assertRaisesRegex(ValueError,'WORKSPACE_CHANGED'): validate_epoch(snap,a['revision'],root)
            b=refresh(root,out); self.assertNotEqual(a['revision'],b['revision'])
            with self.assertRaisesRegex(ValueError,'STALE_DECISION'): validate_epoch(json.loads((out/'current.json').read_text()),a['revision'],root)
    def test_empty_project(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'src'; (root/'org'/'repo').mkdir(parents=True); out=Path(d)/'out'
            refresh(root,out); (root/'org'/'new').mkdir()
            self.assertEqual(refresh(root,out)['delta']['projects_added'],['org/new'])
