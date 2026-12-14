import tempfile
import unittest
from pathlib import Path
from gitev.console import Session

class ConsoleTest(unittest.TestCase):
    def test_shared_session(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'; a.mkdir(); b.mkdir()
            (a/'x.py').write_text('def f(): return 1\n')
            s=Session('one',[str(a),str(b)])
            s.capture(); s.accept(dict(trace_id='one',panel='models',message='choice 0'))
            self.assertFalse(s.accept(dict(trace_id='two',panel='logs',message='other')))
            (a/'x.py').rename(b/'x.py'); s.capture()
            for mode in ('migration','timeline','dashboard'): s.switch(mode)
            self.assertEqual(len(s.frames),2)
            self.assertIn(['x.py::f','x.py::f'],s.frames[-1]['move_candidates'])
            self.assertEqual(len(s.history),1)
            self.assertFalse(s.dump()['execution_authorized'])
            s.capture(); self.assertEqual(len(s.frames),2)
