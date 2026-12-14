import tempfile
import unittest
from pathlib import Path
from uriops.refresh import refresh

class StructuralTest(unittest.TestCase):
    def test_rename_and_move(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'workspace'; out=Path(d)/'state'; a=root/'org'/'source'; a.mkdir(parents=True)
            p=a/'a.py'; p.write_text('def parse(x):\n return x+1\n'); refresh(root,out)
            b=root/'org'/'target'; b.mkdir(); p.unlink(); (b/'b.py').write_text('def decode(x):\n return x+1\n')
            rows=refresh(root,out)['lineage']['structural_candidates']; self.assertEqual(len(rows),1); self.assertFalse(rows[0]['alias_allowed'])
            self.assertEqual(refresh(root,out)['lineage']['structural_candidates'],[])
    def test_copy_and_changed_signature(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'workspace'; out=Path(d)/'state'; a=root/'org'/'source'; a.mkdir(parents=True)
            p=a/'a.py'; p.write_text('def parse(x):\n return x+1\n'); refresh(root,out)
            b=root/'org'/'target'; b.mkdir(); q=b/'b.py'; q.write_text('def decode(x):\n return x+1\n')
            self.assertEqual(refresh(root,out)['lineage']['structural_candidates'],[])
            p.unlink(); q.write_text('def decode(x,y=0):\n return x+1\n'); self.assertEqual(refresh(root,out)['lineage']['structural_candidates'],[])
