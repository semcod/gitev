import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gitev.multi_repo import prepare
from gitev.integration import run

class IntegrationTests(unittest.TestCase):
    def test_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'a'; b=root/'b'; suite=root/'suite'; out=root/'session'
            for p in (a,b,suite): p.mkdir()
            (a/'consumer.py').write_text('from provider import parse\n')
            (b/'provider.py').write_text('def parse(): return 1\n')
            (suite/'test_contract.py').write_text('import unittest\nfrom consumer import parse\nclass Test(unittest.TestCase):\n def test_parse(self): self.assertEqual(parse(),1)\n')
            prepare({'org/a':str(a),'org/b':str(b)},out)
            roots={'org/a':'.','org/b':'.'}; image='python@sha256:'+'a'*64
            def fake(cmd,**kw):
                self.assertIn('--network=none',cmd); self.assertIn('PYTHONPATH=/workspace/org/a/.:/workspace/org/b/.',cmd)
                return SimpleNamespace(returncode=0,stdout='Ran 1 test in 0.01s\nOK\n',stderr='')
            passing=run(out,image,suite,roots,fake)
            self.assertTrue(passing['suite_passed'])
            self.assertEqual(passing['diff']['changes'][0]['diagnostic'],'')
            def regression(cmd,**kw):
                p=fake(cmd,**kw)
                if any('/candidate,dst=' in x for x in cmd): p.returncode=1
                return p
            reg=run(out,image,suite,roots,regression)
            self.assertTrue(reg['diff']['llm_candidate'])
            self.assertIn('Ran 1 test',reg['diff']['changes'][0]['diagnostic'])
            def zero(cmd,**kw): return SimpleNamespace(returncode=0,stdout='Ran 0 tests in 0.01s',stderr='')
            self.assertFalse(run(out,image,suite,roots,zero)['suite_passed'])
            (out/'baseline/org/a/consumer.py').write_text('changed')
            with self.assertRaises(RuntimeError): run(out,image,suite,roots,fake)
