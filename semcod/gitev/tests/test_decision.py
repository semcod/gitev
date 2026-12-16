import unittest,json,io
from unittest.mock import patch
from gitev.decision import decide

REPORT={'hotspots':[{'entity':'repo/a.py','changes':20,'commits':['abc']}],'coupling':[]}
class DecisionTests(unittest.TestCase):
    def test_proposal(self):
        raw={'model':'d1:2b','answers':{'decision':{'type':'choice','choice':'repository'}}}
        with patch('urllib.request.OpenerDirector.open',return_value=io.BytesIO(json.dumps(raw).encode())) as mock:
            result=decide(REPORT)[0]
            self.assertEqual(json.loads(mock.call_args.args[0].data)['model'],'d1:2b')
            self.assertEqual(mock.call_args.args[0].full_url,'http://127.0.0.1:11434/v1/systemone')
            self.assertEqual(result['proposal']['evidence'], ['repo/a.py'])
            self.assertEqual(result['effective_decision'],'collect_evidence')
            self.assertFalse(result['authorized'])
    def test_offline(self):
        with patch('urllib.request.OpenerDirector.open',side_effect=OSError('offline')):
            self.assertEqual(decide(REPORT)[0]['status'],'unavailable')
    def test_remote(self):
        with self.assertRaises(ValueError): decide(REPORT,url='http://example.com')
    def test_invalid(self):
        with patch('urllib.request.OpenerDirector.open',return_value=io.BytesIO(b'{"message":{"content":"{}"}}')):
            self.assertEqual(decide(REPORT)[0]['status'],'unavailable')

    def test_retired_selector_and_wrong_responder(self):
        raw={'model':'d1:3b','answers':{'decision':{'type':'choice','choice':'keep'}}}
        with patch('urllib.request.OpenerDirector.open',return_value=io.BytesIO(json.dumps(raw).encode())) as mock:
            with self.assertRaises(ValueError):
                decide(REPORT, model='d1:3b')
            mock.assert_not_called()
            self.assertEqual(decide(REPORT)[0]['status'], 'unavailable')
