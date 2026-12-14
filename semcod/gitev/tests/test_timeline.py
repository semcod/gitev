import tempfile
import unittest
from pathlib import Path
from gitev.live import Events
from gitev.timeline import read_timeline, render

class TimelineTests(unittest.TestCase):
    def test_trace_and_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'
            Events(p,'a').emit('logs','plan',kind='BUS_PLAN_RECEIPT',plan_event_id='p1',log_event_id='l1')
            Events(p,'b').emit('logs','other')
            rows=read_timeline(p,'a')
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['status'],'observed_unverified')
            self.assertIn('PLAN p1 LOG l1',render(rows))
    def test_partial_and_controls(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'
            Events(p,'a').emit('models','hello\x1b[31m')
            with p.open('ab') as f: f.write(b'bad\n{"partial":')
            rows=read_timeline(p,'a')
            self.assertEqual(len(rows),1)
            self.assertNotIn('\x1b',render(rows))
    def test_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'
            for i in range(3): Events(p,'a').emit('logs',str(i))
            self.assertEqual(read_timeline(p,'a',1)[0]['message'],'2')
