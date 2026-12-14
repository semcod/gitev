import unittest
import tempfile
from pathlib import Path
from gitev.multi_repo import prepare
from gitev.multi_animation import MultiAnimation

class MultiAnimationTest(unittest.TestCase):
    def test_move_and_reverse(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); projects={}
            for name in ('a','b','c'):
                p=root/name; p.mkdir(); projects['org/'+name]=str(p)
            (root/'a'/'core.py').write_text('def parse(x):\n    return x+1\n')
            out=root/'session'; prepare(projects,out); view=MultiAnimation(out)
            a=out/'candidate/org/a/core.py'; b=out/'candidate/org/b/core.py'
            b.write_bytes(a.read_bytes()); view.capture(); self.assertFalse(view.frames[-1]['moves'])
            b.unlink(); view.capture(); a.rename(b); view.capture()
            self.assertEqual(len(view.frames[-1]['moves']),2)
            b.rename(a); view.capture(); self.assertEqual(view.frames[-1]['moves'][0]['source'][0],'org/b')
            self.assertTrue((root/'a/core.py').exists())
