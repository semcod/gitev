import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gitev.sensor_live import observe
from gitev.live import Events

class SensorLiveTests(unittest.TestCase):
    def check(self, codes, expected):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'a'; b=root/'b'; a.mkdir(); b.mkdir()
            seq=iter(codes)
            def runner(cmd, **kwargs):
                self.assertIn('--network=none',cmd)
                self.assertIn('--read-only',cmd)
                return SimpleNamespace(returncode=next(seq),stdout='',stderr='')
            result=observe(a,b,'python@sha256:'+'a'*64,Events(root/'events','test'),runner=runner)
            self.assertEqual(result['trigger'],expected)
            self.assertFalse(result['execution_authorized'])
            self.assertIn(expected,(root/'events').read_text())
    def test_regression(self): self.check([0,0,0,1],'REGRESSION_DETECTED')
    def test_unavailable(self): self.check([0,0,125,1],'EVIDENCE_REQUIRED')
    def test_baseline(self): self.check([0,1,0,1],'BASELINE_FAILED')
    def test_stable(self): self.check([0,0,0,0],'NO_REGRESSION_DETECTED')
