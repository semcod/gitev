import os
import unittest
from gitev.advisor import advise, repair_order
class Fake:
    def __init__(self, risk='1', proceed='true'): self.risk=risk; self.proceed=proceed
    def decide_choice_questions(self,ctx,params):
        a={'strategy':'deterministic','risk':self.risk,'proceed':self.proceed}
        return dict(status='proposed',advisory_only=True,execution_allowed=False,executed=False,answers=a,probabilities={q['id']:{o:float(o==a[q['id']]) for o in q['options']} for q in params['questions']},decision_event_id='d1-test')
class TestAdvisor(unittest.TestCase):
    def test_advisory(self):
        r=advise([], 'import','py311',Fake(),None)
        self.assertEqual(r['status'],'advisory'); self.assertFalse(r['authorized']); self.assertEqual(repair_order(r)[-1],'qwen3:8b')
    def test_risk(self): self.assertEqual(advise([], 'import','py311',Fake(risk='4'),None)['status'],'blocked')
    def test_negation(self): self.assertEqual(advise([], 'import','py311',Fake(proceed='false'),None)['status'],'blocked')
    def test_invalid(self): self.assertEqual(advise([], 'import','py311',object(),None)['status'],'blocked')
class TestCloudAdvisorTransport(unittest.TestCase):
    def test_cloud_post_json_uses_api_oqllm(self):
        import io, json
        from unittest.mock import patch
        from gitev.advisor import _cloud_post_json
        with patch.dict('os.environ', {'OQLLM_API_KEY': 'test-key'}, clear=False):
            os.environ.pop('OQLLM_URL', None)
            with patch('urllib.request.OpenerDirector.open', return_value=io.BytesIO(b'{"model":"d1:2b"}')) as mock:
                self.assertEqual(_cloud_post_json('http://127.0.0.1:11437', '/v1/decide', {'x': 1}, 5), {'model': 'd1:2b'})
                req = mock.call_args.args[0]
                self.assertEqual(req.full_url, 'https://api.oqllm.com/v1/decide')
                self.assertEqual(req.headers['Authorization'], 'Bearer test-key')
