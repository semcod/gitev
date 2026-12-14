import tempfile
import unittest
from pathlib import Path
from gitev.registry import store, history

class RegistryTests(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'history.db'
            r = dict(entity='repo/a.py', proposal={'decision':'package'}, policy_status='insufficient_evidence', missing_evidence=['cost'], facts={'changes':20})
            store(path,[r,r]); self.assertEqual(len(history(path)),1)
            store(path,[dict(r,facts={'changes':21})]); rows=history(path,'repo/a.py')
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0]['hypothesis_id'],rows[1]['hypothesis_id'])
            self.assertFalse(rows[0]['authorized'])
            self.assertEqual(rows[0]['counterarguments'],[]); self.assertEqual(rows[0]['missing_evidence'],['cost'])
            self.assertEqual(history(path,'other'),[])
