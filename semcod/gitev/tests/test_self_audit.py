import tempfile
import unittest
from pathlib import Path
from gitev.self_audit import audit

class AuditTest(unittest.TestCase):
    def test_structure_without_history(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'gitev'; p.mkdir()
            (p/'a.py').write_text('from .b import f\ndef g():\n    return f()\n')
            (p/'b.py').write_text('def f():\n    return 1\n')
            r=audit(d); rows={x['module']:x for x in r['modules']}
            self.assertEqual(rows['b']['consumers'],['a'])
            self.assertEqual(r['history_status'],'unavailable')
            self.assertFalse(r['execution_authorized'])
