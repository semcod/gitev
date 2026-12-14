import tempfile
import unittest
from pathlib import Path
from gitev.console import Session
from gitev.four_state import prepare

class AutoViewTests(unittest.TestCase):
    def test_real_four_states(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'a'; b=root/'b'; a.mkdir(); b.mkdir()
            (a/'core.py').write_text('def parse(x):\n    return x+1\n')
            out=root/'session'; prepare(a,b,out)
            s=Session('t',[out/'candidate/source',out/'candidate/target'],sandbox=out,auto=True)
            s.accept(dict(trace_id='t',panel='architecture',message='ready',kind='SNAPSHOT_CREATED'))
            self.assertEqual(s.mode,'four-state')
            (out/'candidate/source/core.py').unlink()
            (out/'candidate/target/core.py').write_text((a/'core.py').read_text())
            s.capture()
            self.assertTrue(any(r[0]=='-' and '::parse' in r[1] for r in s.four_rows[1]))
            self.assertTrue(any(r[0]=='+' and '::parse' in r[1] for r in s.four_rows[3]))
            (out/'baseline/source/core.py').write_text('changed')
            s.capture(); self.assertFalse(s.four_rows); self.assertIn('drift',s.four_error)
    def test_manual_override_and_trace(self):
        s=Session('t',[],auto=True)
        event=dict(trace_id='other',panel='logs',message='move',kind='EXTRACTION_STARTED')
        s.accept(event); self.assertEqual(s.mode,'dashboard')
        event['trace_id']='t'; s.accept(event); self.assertEqual(s.mode,'migration')
        s.switch('timeline'); s.accept(event); self.assertEqual(s.mode,'timeline')
