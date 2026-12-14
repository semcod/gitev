import unittest,tempfile,subprocess
from gitev.sensors import snapshot,compare
class Sensors(unittest.TestCase):
    def test_regression(self):
        def s(x): return {'image':'same','probes':{'unit':{'status':x,'log':'error'}}}
        self.assertTrue(compare(s('pass'),s('fail'))['llm_candidate'])
        self.assertFalse(compare(s('fail'),s('fail'))['llm_candidate'])
        self.assertFalse(compare(s('pass'),s('unavailable'))['llm_candidate'])
    def test_docker_contract(self):
        def run(cmd,**kw):
            self.assertIn('--network=none',cmd); self.assertIn('--read-only',cmd)
            return subprocess.CompletedProcess(cmd,0,'','Ran 0 tests')
        with tempfile.TemporaryDirectory() as d:
            r=snapshot(d,'python@sha256:'+'a'*64,'before',lambda e:None,run)
        self.assertEqual(r['probes']['unit']['status'],'unavailable')
