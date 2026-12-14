import tempfile
import unittest
from pathlib import Path
from uriops.refresh import refresh

class LineageTest(unittest.TestCase):
    def test_split(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'workspace'; out=Path(d)/'state'; a=root/'org'/'source'; a.mkdir(parents=True)
            (a/'a.py').write_text('def parse(x):\n return x+1\n')
            (a/'b.py').write_text('def validate(x):\n return x>0\n')
            refresh(root,out)
            for file,target in [('a.py','parser'),('b.py','validator')]:
                dest=root/'org'/target; dest.mkdir(); (a/file).rename(dest/file)
            r=refresh(root,out)
            self.assertEqual(len(r['lineage']['moves']),2)
            self.assertEqual(len(r['lineage']['split_candidates']),1)
            self.assertFalse(r['lineage']['moves'][0]['alias_allowed'])
            self.assertEqual(refresh(root,out)['lineage']['moves'],[])
    def test_copy_not_move(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'workspace'; out=Path(d)/'state'; a=root/'org'/'source'; a.mkdir(parents=True)
            code='def parse(x):\n return x+1\n'; (a/'a.py').write_text(code); refresh(root,out)
            b=root/'org'/'copy'; b.mkdir(); (b/'a.py').write_text(code)
            self.assertEqual(refresh(root,out)['lineage']['moves'],[])
