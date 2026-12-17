import os
import unittest,json,io
from unittest.mock import patch
from gitev.decision import decide

REPORT={'hotspots':[{'entity':'repo/a.py','changes':20,'commits':['abc']}],'coupling':[]}
class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'OQLLM_API_KEY': 'test-key'})
        self.env.start()
        os.environ.pop('OQLLM_URL', None)

    def tearDown(self):
        self.env.stop()

    def test_proposal(self):
        raw={'model':'d1:2b','answers':{'decision':'repository'}}
        with patch('urllib.request.OpenerDirector.open',return_value=io.BytesIO(json.dumps(raw).encode())) as mock:
            result=decide(REPORT)[0]
            body=json.loads(mock.call_args.args[0].data)
            self.assertEqual(body['model'],'d1:2b')
            self.assertEqual(mock.call_args.args[0].full_url,'https://api.oqllm.com/v1/decide')
            self.assertEqual(mock.call_args.args[0].headers['Authorization'],'Bearer test-key')
            self.assertEqual(body['questions'][0]['id'],'decision')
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
        raw={'model':'d1:3b','answers':{'decision':'keep'}}
        with patch('urllib.request.OpenerDirector.open',return_value=io.BytesIO(json.dumps(raw).encode())) as mock:
            with self.assertRaises(ValueError):
                decide(REPORT, model='d1:3b')
            mock.assert_not_called()
            self.assertEqual(decide(REPORT)[0]['status'], 'unavailable')
