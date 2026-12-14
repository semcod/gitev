import unittest
from gitev.falsification import assess
from gitev.policy import evaluate

class FalsificationTests(unittest.TestCase):
    def test_missing_is_not_rejection(self):
        self.assertEqual(assess({})['status'], 'inconclusive')
    def test_counterevidence(self):
        result = evaluate({'facts': {'generated_code': True}, 'proposal': {'decision': 'package'}, 'status': 'advisory'})
        self.assertEqual(result['policy_status'], 'rejected')
        self.assertFalse(result['authorized'])
        self.assertEqual(result['effective_decision'], 'collect_evidence')
    def test_not_falsified(self):
        self.assertEqual(assess(dict(generated_code=False, one_time_migration=False, external_coupling_high=False, monthly={'a':3,'b':3,'c':3}))['status'], 'not_falsified')
    def test_burst(self):
        self.assertIn('concentrated_change_burst_review', assess({'monthly':{'a':90,'b':5,'c':5}})['unknown'])
