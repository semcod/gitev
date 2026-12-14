import tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from gitev.four_state import prepare, compare

class FourState(unittest.TestCase):
    def test_isolation_and_regression(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); a=r/'a'; b=r/'b'; a.mkdir(); b.mkdir(); (a/'x.py').write_text('x=1'); (b/'y.py').write_text('y=2'); out=r/'run'
            prepare(a,b,out); (out/'candidate/source/x.py').write_text('x=3')
            self.assertEqual((a/'x.py').read_text(),'x=1')
            def runner(cmd,**kw):
                fail=any('candidate/source' in x for x in cmd) and 'unittest' in cmd
                return SimpleNamespace(returncode=int(fail),stdout='',stderr='failure' if fail else 'Ran 1 tests')
            report=compare(out,'python@sha256:'+'a'*64,runner)
            self.assertTrue(report['source']['diff']['llm_candidate']); self.assertFalse(report['target']['diff']['llm_candidate'])
            (out/'baseline/source/x.py').write_text('drift')
            with self.assertRaises(RuntimeError): compare(out,'python@sha256:'+'a'*64,runner)
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); a=r/'a'; b=r/'b'; a.mkdir(); b.mkdir(); (a/'link').symlink_to(b)
            with self.assertRaises(ValueError): prepare(a,b,r/'out')
