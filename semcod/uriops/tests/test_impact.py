import tempfile
import unittest
from pathlib import Path
from uriops.impact import graph, affected

class ImpactTests(unittest.TestCase):
    def test_transitive_and_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,deps in [('a',[]),('b',['a>=1']),('c',['b']),('d',[])]:
                p=root/'org'/name; p.mkdir(parents=True)
                (p/'pyproject.toml').write_text(f'[project]\nname="{name}"\ndependencies={deps!r}\n')
            g=graph(root)
            self.assertEqual(affected(g,g,['org/a'])['projects'],['org/a','org/b','org/c'])
            self.assertEqual(affected(g,{},['org/a'])['projects'],['org/a','org/b','org/c'])
    def test_cycle(self):
        g={'edges':[['a','b'],['b','a']]}
        self.assertEqual(affected(g,g,['a'])['projects'],['a','b'])
        self.assertFalse(affected(g,g,['a'])['complete'])
