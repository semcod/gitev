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
  self.assertEqual(sum(x['status']=='draft' for x in projections()),21); self.assertTrue(all(not x['execution_allowed'] for x in projections()))
 def test_model_repair_scope(self):
  from conditions import requirements
  op='refactor.model_repair'
  self.assertEqual(validate_args(op,{'project':'a/b','source':'a/b/core.py'})['project'],'a/b')
  for source in ('a/c/core.py','a/b/core.js','a/b/../core.py'):
   with self.assertRaises(ValueError): validate_args(op,{'project':'a/b','source':source})
  self.assertIn('model_authorized',requirements(op)['pre'])
