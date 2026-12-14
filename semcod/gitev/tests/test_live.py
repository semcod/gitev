import unittest,tempfile,json
from pathlib import Path
from gitev.live import architecture,Events
class LiveTest(unittest.TestCase):
    def test_diff(self):
        s={'inventory':[{'project':'a/b'}],'dependency_graph':{'edges':[]},'revision':'abc'}
        lines=architecture(s,{'projects':['a/c'],'edges':[]})
        self.assertIn('  + a/c',lines); self.assertIn('  - a/b',lines)
    def test_events(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events'; e=Events(p,'test'); e.emit('logs','started'); e.emit('policy','blocked')
            self.assertEqual([json.loads(x)['panel'] for x in p.read_text().splitlines()],['logs','policy'])
