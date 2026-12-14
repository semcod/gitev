import unittest
from gitev.policy import evaluate

class PolicyTests(unittest.TestCase):
    def test_extraction_blocked(self):
        r=evaluate({'facts':{'changes':100,'active_months':12,'coupling':[{'jaccard':.9}]},'status':'advisory','proposal':{'decision':'repository'}})
        self.assertEqual(r['effective_decision'],'collect_evidence')
        self.assertIn('contract_validated',r['missing_evidence'])
        self.assertFalse(r['authorized'])
    def test_keep(self):
        r=evaluate({'facts':{},'status':'advisory','proposal':{'decision':'keep'}})
        self.assertEqual(r['effective_decision'],'keep')
        self.assertFalse(r['authorized'])
    def test_unavailable(self):
        self.assertEqual(evaluate({'facts':{},'status':'unavailable'})['effective_decision'],'collect_evidence')
