import unittest
from pathlib import Path
from contracts import compile_typed, validate_args, projections
S=(Path(__file__).parents[1]/'examples/typed.refactor').read_text()
class Tests(unittest.TestCase):
 def test_compile(self):
  p=compile_typed(S); self.assertEqual(p['steps'][1]['arguments']['symbol'],'parse'); self.assertFalse(p['execution_authorized'])
 def test_traversal(self):
  with self.assertRaises(ValueError): compile_typed(S.replace('gitev/core.py','../core.py'))
 def test_missing(self):
  with self.assertRaises(ValueError): validate_args('refactor.move_file',{'source':'a/b/c'})
 def test_unknown(self):
  with self.assertRaises(ValueError): validate_args('release.deploy',{})
 def test_duplicate(self):
  with self.assertRaises(ValueError): compile_typed(S.replace('"symbol":"parse"','"symbol":"parse","symbol":"other"'))
 def test_projection(self):
  self.assertEqual(sum(x['status']=='draft' for x in projections()),20); self.assertTrue(all(not x['execution_allowed'] for x in projections()))
