import unittest
from gitev.repair_animation import emit_diff
from gitev.console import Session

class RepairAnimation(unittest.TestCase):
    def test_reverse(self):
        session=Session('t', [], auto=True)
        class Sink:
            def emit(self,panel,message,**kw):
                session.accept(dict(panel=panel,message=message,trace_id='t',**kw))
        emit_diff(Sink(),b'x=1\n',b'x=2\n','source','a.py','REPAIR_DIFF_FORWARD')
        self.assertEqual(session.mode,'repair')
        self.assertIn('+x=2',session.repair_rows)
        emit_diff(Sink(),b'x=2\n',b'x=1\n','source','a.py','REPAIR_DIFF_REVERSE')
        self.assertIn('+x=1',session.repair_rows)
        self.assertIn('-x=2',session.repair_rows)
