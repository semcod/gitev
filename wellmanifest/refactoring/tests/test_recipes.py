import json, unittest
from pathlib import Path
from recipes import expand
from compiler import compile_plan

class RecipeTests(unittest.TestCase):
    def setUp(self): self.spec=json.loads(Path('examples/recipe.json').read_text())
    def test_expansion(self):
        dsl,p=expand(self.spec)
        self.assertEqual(compile_plan(dsl)['steps'],p['steps'])
        self.assertEqual(len(p['steps']),9)
        self.assertFalse(p['execution_authorized'])
        self.assertEqual(p['refresh_after_steps'],['extract','import0'])
        self.assertEqual(expand(self.spec),(dsl,p))
    def test_scope(self):
        self.spec['scope']='scope://github.com/other/repo'
        with self.assertRaises(ValueError): expand(self.spec)
    def test_duplicate(self):
        self.spec['consumers']*=2
        with self.assertRaises(ValueError): expand(self.spec)
    def test_invalid_path(self):
        self.spec['target']='semcod/parser/../core.py'
        with self.assertRaises(ValueError): expand(self.spec)
    def test_header_injection(self):
        self.spec['name']='A\nEND'
        with self.assertRaises(ValueError): expand(self.spec)
