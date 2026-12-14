import unittest,json
from pathlib import Path
from reference import evaluate,KEYS
class Gate(unittest.TestCase):
 def plan(self): return json.loads(Path('examples/plan.json').read_text())
 def test_missing(self): self.assertEqual(evaluate(self.plan())['status'],'BLOCKED')
 def test_ready(self):
  p=self.plan(); p['evidence']={k:True for k in KEYS}; r=evaluate(p); self.assertEqual(r['status'],'ELIGIBLE_FOR_AUTHORITY_REVIEW'); self.assertFalse(r['execution_authorized'])
 def test_unknown(self):
  p=self.plan(); p['operation']='shell'; self.assertIn('UNKNOWN_OPERATION',evaluate(p)['errors'])
 def test_stale(self):
  p=self.plan(); p['evidence']['epoch_current']=False; self.assertIn('EPOCH_CURRENT',evaluate(p)['errors'])
 def test_truthy(self):
  p=self.plan(); p['evidence']['static_ready']='true'; self.assertIn('STATIC_READY',evaluate(p)['errors'])
