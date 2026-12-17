import io
import json
import os
import unittest
from unittest.mock import patch
from gitev.stream import PATCH_SCHEMA, generate
class Events:
    def __init__(self): self.rows=[]
    def emit(self,p,m,**metadata): self.rows.append((p,m))
class Backend:
    def __init__(self,answers,error=None):
        self.answers=list(answers); self.error=error; self.requests=[]
    def open(self,req,timeout):
        self.request=json.loads(req.data); self.requests.append(self.request)
        assert req.full_url == 'https://api.oqllm.com/v1/chat/completions'
        if self.error is not None:
            return io.BytesIO(json.dumps(self.error).encode())
        content, reason = self.answers.pop(0)
        return io.BytesIO(json.dumps({'model': self.request['model'], 'choices':[{'message':{'role':'assistant','content':content},'finish_reason':reason}], 'usage':{'prompt_tokens':10,'completion_tokens':5}}).encode())
class StreamTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'OQLLM_API_KEY':'test-key'}); self.env.start()
        os.environ.pop('OQLLM_URL', None)
    def tearDown(self):
        self.env.stop()
    def test_private_default(self):
        e=Events(); b=Backend([('secret','stop')])
        r=generate('private',e,opener=b)
        self.assertEqual(r['content'],'secret'); self.assertFalse(r['authorized']); self.assertNotIn('secret',str(e.rows)); self.assertNotIn('private',str(e.rows)); self.assertIs(b.request['stream'],False)
    def test_preview(self):
        e=Events(); generate('hello',e,show_content=True,opener=Backend([('world','stop')]))
        self.assertIn('hello',str(e.rows)); self.assertIn('world',str(e.rows))
    def test_incomplete(self):
        e=Events()
        with self.assertRaises(ValueError): generate('x',e,opener=Backend([('x','length')]))
        self.assertIn('NOT GRANTED',str(e.rows))
    def test_backend_error(self):
        e=Events()
        with self.assertRaises(ValueError): generate('x',e,opener=Backend([],error={'error':'secret'}))
        self.assertNotIn('secret',str(e.rows))
    def test_response_format_forwarded(self):
        e=Events(); b=Backend([('{}','stop')])
        generate('x',e,opener=b,response_format=PATCH_SCHEMA)
        self.assertEqual(b.request['response_format']['json_schema']['schema'],PATCH_SCHEMA)
        b_default=Backend([('{}','stop')])
        generate('x',e,opener=b_default)
        self.assertNotIn('response_format',b_default.request)
    def test_default_qwen35_settings(self):
        e=Events(); b=Backend([('{}','stop')])
        generate('x',e,opener=b)
        self.assertEqual(b.request['model'],'qwen3.5:4b')
        self.assertEqual(b.request['reasoning_effort'],'none')
        self.assertEqual(b.request['seed'],42)
        self.assertEqual(b.request['max_tokens'],2048)
        self.assertIs(b.request['stream'],False)

    def test_substituted_model(self):
        for model in ('qwen3:4b', 'unrelated', None):
            class Liar(Backend):
                def open(self, req, timeout):
                    body=json.loads(req.data)
                    return io.BytesIO(json.dumps({'model':model,'choices':[{'message':{'content':'x'},'finish_reason':'stop'}]}).encode())
            with self.assertRaises(ValueError):
                generate('x', Events(), opener=Liar([]))
