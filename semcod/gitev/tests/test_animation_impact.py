import tempfile
import unittest
from pathlib import Path
from gitev.animation import snapshot, frame
from gitev.animation_impact import enrich

class ImpactTest(unittest.TestCase):
    def test_planned_and_observed(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'; a.mkdir(); b.mkdir()
            (a/'core.py').write_text('def parse(x):\n return x+1\n')
            (a/'client.py').write_text('from core import parse\nparse(1)\n')
            old=[snapshot(a),snapshot(b)]
            f=enrich(frame(old,old),[a,b],['core.py::parse'])
            self.assertEqual(f['reference_hints'][0],{'client.py':['parse']})
            (a/'core.py').rename(b/'core.py')
            f=enrich(frame(old,[snapshot(a),snapshot(b)]),[a,b])
            self.assertEqual(f['reference_hints'][0],{'client.py':['parse']})
    def test_no_candidates(self):
        self.assertEqual(enrich({'move_candidates':[]},['missing','missing'])['reference_hints'],[{},{}])
