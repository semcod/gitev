import tempfile, unittest
from pathlib import Path
from gitev.dsl_view import PlanView
from gitev.animation import snapshot
class TestDSL(unittest.TestCase):
    def test_move(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'; a.mkdir(); b.mkdir()
            f=a/'core.py'; f.write_text('def parse(x):\n    return x+1\n')
            plan={'schema':'wellmanifest.refactoring/plan/v1','version':2,'steps':[{'id':'move','operation':'refactor.move_symbol','after':[],'arguments':{'source':'org/a/core.py','target':'org/b/core.py','symbol':'parse'}}]}
            v=PlanView(plan,[a,b],['org/a','org/b'])
            def row(): return v.rows([snapshot(a),snapshot(b)])[0]
            self.assertEqual(row()['status'],'PLANNED')
            (b/'core.py').write_bytes(f.read_bytes()); self.assertEqual(row()['status'],'COPY_CANDIDATE')
            f.unlink(); self.assertEqual(row()['status'],'OBSERVED_MATCH'); self.assertFalse(row()['verified'])
