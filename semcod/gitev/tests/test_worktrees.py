import tempfile
import unittest
from pathlib import Path
from gitev.worktrees import git, prepare, inspect

class WorktreeTest(unittest.TestCase):
    def test_variants(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'repo'; root.mkdir(); git(root,'init'); git(root,'config','user.name','Test'); git(root,'config','user.email','test@example.org')
            (root/'a.py').write_text('x=1\n'); git(root,'add','.'); git(root,'commit','-m','initial')
            out=Path(d)/'session'; prepare({'org/repo':str(root)},out,('baseline','candidate','alternative'))
            (out/'candidate/org/repo/a.py').write_text('x=2\n')
            result=inspect(out)
            self.assertTrue(result['candidate']['org/repo']['changes']); self.assertFalse(result['baseline']['org/repo']['changes']); self.assertFalse(result['alternative']['org/repo']['changes'])
            self.assertEqual((root/'a.py').read_text(),'x=1\n')
            (root/'dirty').touch()
            with self.assertRaises(ValueError): prepare({'org/repo':str(root)},Path(d)/'other')
    def test_invalid_variant(self):
        with self.assertRaises(ValueError): prepare({'org/repo':'.'},'/tmp/unused',('../bad',))
