import tempfile
import unittest
from pathlib import Path
from uriops.import_graph import graph
from uriops.impact import affected

class ImportGraphTests(unittest.TestCase):
    def test_src_layout_and_transitive(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for repo,mod,code in [('a','alpha','raise RuntimeError("never execute")'),('b','beta','from alpha import x'),('c','gamma','import beta')]:
                p=root/'org'/repo/'src'/mod; p.mkdir(parents=True); (p/'__init__.py').write_text(code)
            g=graph(root)
            self.assertEqual(g['edges'],[['org/b','org/a'],['org/c','org/b']])
            self.assertEqual(affected(g,g,['org/a'])['projects'],['org/a','org/b','org/c'])
    def test_ambiguity_and_syntax(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for repo,mod,code in [('a','shared',''),('b','shared',''),('c','consumer','import shared'),('d','broken','def :')]:
                p=root/'org'/repo; p.mkdir(parents=True); (p/(mod+'.py')).write_text(code)
            g=graph(root)
            self.assertEqual(g['ambiguous'],['shared']); self.assertEqual(g['unknown'],['org/d']); self.assertEqual(len(g['edges']),2)
