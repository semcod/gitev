import tempfile
import unittest
from pathlib import Path
from gitev.animation import snapshot, frame

class AnimationTests(unittest.TestCase):
    def test_move(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a'; b=Path(tmp)/'b'; a.mkdir(); b.mkdir()
            p=a/'core.py'; p.write_text('def parse(x):\n    return x+1\n')
            before=[snapshot(a),snapshot(b)]
            p.rename(b/'core.py')
            f=frame(before,[snapshot(a),snapshot(b)])
            self.assertIn(['core.py::parse','core.py::parse'],f['move_candidates'])
            self.assertIn(('-', 'core.py::parse'),f['rows'][0])
    def test_copy_not_move(self):
        self.assertEqual(frame([{'a':'x'},{}],[{'a':'x'},{'b':'x'}])['move_candidates'],[])
    def test_modified(self):
        self.assertEqual(frame([{'a':'x'},{}],[{'a':'y'},{}])['rows'][0],[('~','a')])
    def test_tree_fold(self):
        from gitev.animation import tree_rows
        rows=[('+','src/core.py'),('+','src/core.py::parse')]
        self.assertEqual([x[1] for x in tree_rows(rows)],['src/','src/core.py','src/core.py::parse'])
        self.assertEqual([x[1] for x in tree_rows(rows,{'src/'})],['src/'])
        self.assertEqual(len(tree_rows(rows,{'src/core.py'})),2)
    def test_arrow(self):
        from gitev.animation import arrow
        self.assertEqual(arrow(5,2),'==>  ')
        self.assertEqual(len(arrow(5,9)),5)
