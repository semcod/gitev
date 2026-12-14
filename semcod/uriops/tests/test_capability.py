import json
import tempfile
import unittest
from pathlib import Path
from uriops.refresh import refresh

class CapabilityTest(unittest.TestCase):
    def test_move_candidate_persists_without_alias(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'ws'; out=Path(d)/'state'; a=root/'org'/'a'; a.mkdir(parents=True)
            p=a/'f.py'; p.write_text('def f(x):\n return x+1\n')
            refresh(root,out)
            read=lambda: json.loads((out/'current.json').read_text())['capabilities'][0]
            old=read()['urn']; b=root/'org'/'b'; b.mkdir(); p.rename(b/'f.py')
            first=refresh(root,out); row=read()
            self.assertEqual(row['candidate_predecessor'],old)
            self.assertNotEqual(row['urn'],old)
            self.assertFalse(row['alias_allowed']); self.assertFalse(row['execution_allowed'])
            self.assertEqual(first['revision'],refresh(root,out)['revision'])
            self.assertEqual(read(),row)
    def test_changed_body_new_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'ws'; out=Path(d)/'state'; a=root/'org'/'a'; a.mkdir(parents=True)
            p=a/'f.py'; p.write_text('def f(x):\n return x+1\n'); refresh(root,out)
            read=lambda: json.loads((out/'current.json').read_text())['capabilities'][0]
            old=read()['urn']; p.write_text('def f(x):\n return x+2\n'); refresh(root,out)
            self.assertNotEqual(read()['urn'],old); self.assertEqual(read()['candidate_predecessor'],old)
