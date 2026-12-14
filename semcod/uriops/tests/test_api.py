import unittest
from uriops.api import dispatch,translate
class ApiTest(unittest.TestCase):
    def test_registry(self):
        r=dispatch('uriops://registry/list'); self.assertFalse(r['authorized']); self.assertTrue(r['receipt_urn'].startswith('urn:uriops:receipt:'))
    def test_unknown(self):
        with self.assertRaises(ValueError): dispatch('uriops://shell/run')
    def test_parameters(self):
        with self.assertRaises(ValueError): dispatch('uriops://git/plan',{'source':'x'})
    def test_nl(self):
        self.assertEqual(translate('Pokaż rejestr'),'uriops://registry/list'); self.assertIsNone(translate('delete repo'))
