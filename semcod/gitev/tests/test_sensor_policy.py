import unittest
from gitev.sensor_policy import packet
class PolicyFacts(unittest.TestCase):
    def test_regression(self):
        p=packet({'changes':[{'sensor':'syntax','classification':'stable'},{'sensor':'unit','classification':'regression','diagnostic':'secret'}]},budget_available=True)
        self.assertTrue(p['facts']['EVIDENCE_COMPLETE']); self.assertTrue(p['facts']['REGRESSION']); self.assertFalse(p['authorized']); self.assertNotIn('secret',str(p))
    def test_missing(self):
        self.assertFalse(packet({'changes':[]})['facts']['EVIDENCE_COMPLETE'])
    def test_unknown(self):
        self.assertFalse(packet({'changes':[{'sensor':'syntax','classification':'unknown'},{'sensor':'unit','classification':'stable'}]})['facts']['EVIDENCE_COMPLETE'])
    def test_integration_regression(self):
        p=packet({'changes':[{'sensor':'integration','classification':'regression','before':'pass','after':'fail'}]},budget_available=True)
        self.assertTrue(p['facts']['EVIDENCE_COMPLETE'])
        self.assertTrue(p['facts']['REGRESSION'])
        self.assertFalse(p['authorized'])
        self.assertFalse(packet({'changes':[{'sensor':'integration','classification':'unknown'}]})['facts']['EVIDENCE_COMPLETE'])
        self.assertFalse(packet({'changes':[{'sensor':'syntax','classification':'stable'}]})['facts']['EVIDENCE_COMPLETE'])
