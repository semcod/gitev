import tempfile, unittest
from pathlib import Path
from gitev.tui import View,Tail
class ConsoleTest(unittest.TestCase):
    def test_filter(self):
        v=View('a'); self.assertFalse(v.accept({'panel':'logs','trace_id':'b','message':'no'})); self.assertTrue(v.accept({'panel':'models','trace_id':'a','message':'ok\x1b'})); self.assertNotIn('\x1b',v.lines['models'][0])
    def test_partial(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events'; p.write_text('{"panel":"logs","message":"ok"}'); v=View(); t=Tail(p); t.poll(v); self.assertFalse(v.lines['logs']); p.write_text(p.read_text()+'\n'); t.poll(v); t.poll(v); self.assertEqual(len(v.lines['logs']),1)
