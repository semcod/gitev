import unittest
from contracts import validate_args, compile_typed
from conditions import requirements, check
from registry_compiler import compile_registry

class ConsolidationContracts(unittest.TestCase):
 def test_compile(self):
  from pathlib import Path
  plan=compile_typed((Path(__file__).parents[1]/'examples/consolidation.refactor').read_text())
  self.assertEqual(len(plan['steps']),6)
  self.assertFalse(plan['execution_authorized'])
 def test_invalid(self):
  args=dict(source='a/b/core.py',target='a/c/core.py',symbol='f',target_symbol='g',evidence_ref='urn:sha256:'+'a'*64)
  for change in ({'target':'a/../core.py'},{'evidence_ref':'fake'},{'target':args['source']}):
   with self.assertRaises(ValueError): validate_args('refactor.remove_duplication',args|change)
  with self.assertRaises(ValueError): validate_args('maintenance.update_dependency',dict(project='a/b',dependency='foo',version_pin='>=1'))
 def test_gate(self):
  op='refactor.remove_duplication'
  self.assertIn('license_checked',requirements(op)['pre'])
  self.assertIn('registry_refreshed',requirements(op)['post'])
  step=dict(id='s1',operation=op,arguments=dict(source='a/b/core.py',target='a/c/core.py',symbol='f',target_symbol='g',evidence_ref='urn:sha256:'+'a'*64))
  self.assertEqual(check(step,{},'rev')['status'],'BLOCKED')
  self.assertFalse(check(step,{},'rev')['execution_authorized'])
 def test_registry(self):
  row=next(r for r in compile_registry()['operations'] if r['operation']=='refactor.remove_duplication')
  self.assertTrue(row['contract_defined']); self.assertFalse(row['execution_allowed'])
