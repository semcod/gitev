import unittest
from policy_bridge import evaluate, FIELDS

def sym(n): return {'node':'symbol','name':n}
def lit(v): return {'node':'literal','value':v}
def rule(value): return {'id':'READY','condition':lit(True),'actions':[{'opcode':'RECORD','payload':{'node':'sequence','items':[sym('PROPOSAL_STATUS'),lit(value)]},'guard':None}]}
class Bridge(unittest.TestCase):
    def test_ready(self):
        r=evaluate({'rules':[rule('ELIGIBLE_FOR_AUTHORITY_REVIEW')]},dict.fromkeys(FIELDS,True)); self.assertEqual(r['status'],'ELIGIBLE_FOR_AUTHORITY_REVIEW'); self.assertFalse(r['execution_authorized'])
    def test_missing(self):
        with self.assertRaises(ValueError): evaluate({'rules':[]},{})
    def test_false(self):
        self.assertEqual(evaluate({'rules':[rule('ELIGIBLE_FOR_AUTHORITY_REVIEW')]},dict.fromkeys(FIELDS,False))['status'],'BLOCKED')
    def test_conflict(self):
        self.assertEqual(evaluate({'rules':[rule('BLOCKED'),rule('ELIGIBLE_FOR_AUTHORITY_REVIEW')]},dict.fromkeys(FIELDS,True))['status'],'BLOCKED')
    def test_unknown(self):
        r=rule('BLOCKED'); r['actions'][0]['opcode']='EXECUTE'
        with self.assertRaises(ValueError): evaluate({'rules':[r]},dict.fromkeys(FIELDS,True))
