import tempfile, unittest
from pathlib import Path
from gitev.live import Events
from gitev.animation_events import project
from gitev.operations import observed_migration_plan
from unittest.mock import patch

class Tests(unittest.TestCase):
    def test_receipt_projection(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'events.jsonl'; events=Events(path,'a')
            with patch('gitev.operations.migration_plan_bus',return_value={'plan_event_id':'p','log_event_id':'l'}):
                observed_migration_plan('a','b',['x'],state='s',principal='local:test',events=events)
            self.assertEqual(project(path,'a')[0]['log_event_id'],'l')
            self.assertEqual(project(path,'b'),[])
            with path.open('a') as f: f.write('{')
            self.assertEqual(len(project(path,'a')),1)
    def test_failure_no_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'events.jsonl'
            with patch('gitev.operations.migration_plan_bus',side_effect=RuntimeError):
                with self.assertRaises(RuntimeError): observed_migration_plan('a','b',['x'],state='s',principal='local:test',events=Events(path,'a'))
            self.assertEqual(project(path,'a'),[])
