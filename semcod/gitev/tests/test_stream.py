import io
import json
import unittest
from gitev.stream import PATCH_SCHEMA, generate
class Events:
    def __init__(self): self.rows=[]
    def emit(self,p,m,**metadata): self.rows.append((p,m))
class Backend:
    def __init__(self,frames): self.frames=frames
    def open(self,req,timeout):
        self.request=json.loads(req.data)
        return io.BytesIO(b''.join(json.dumps({'model': self.request['model'], **x}).encode()+b'\n' for x in self.frames))
class StreamTests(unittest.TestCase):
    def test_private_default(self):
        e=Events(); b=Backend([{'message':{'content':'secret'},'done':False},{'done':True,'eval_count':3}])
        r=generate('private',e,opener=b)
        self.assertEqual(r['content'],'secret'); self.assertFalse(r['authorized']); self.assertNotIn('secret',str(e.rows)); self.assertNotIn('private',str(e.rows)); self.assertTrue(b.request['stream'])
    def test_preview(self):
        e=Events(); generate('hello',e,show_content=True,opener=Backend([{'message':{'content':'world'},'done':True}]))
        self.assertIn('hello',str(e.rows)); self.assertIn('world',str(e.rows))
    def test_incomplete(self):
        e=Events()
        with self.assertRaises(ValueError): generate('x',e,opener=Backend([{'message':{'content':'x'}}]))
        self.assertIn('NOT GRANTED',str(e.rows))
    def test_backend_error(self):
        e=Events()
        with self.assertRaises(ValueError): generate('x',e,opener=Backend([{'error':'secret'}]))
        self.assertNotIn('secret',str(e.rows))
    def test_response_format_forwarded(self):
        e=Events(); b=Backend([{'message':{'content':'{}'},'done':True}])
        generate('x',e,opener=b,response_format=PATCH_SCHEMA)
        self.assertEqual(b.request['format'],PATCH_SCHEMA)
        b_default=Backend([{'message':{'content':'{}'},'done':True}])
        generate('x',e,opener=b_default)
        self.assertNotIn('format',b_default.request)
    def test_default_qwen35_settings(self):
        e=Events(); b=Backend([{'message':{'content':'{}'},'done':True}])
        generate('x',e,opener=b)
        self.assertEqual(b.request['model'],'qwen3.5:4b')
        self.assertIs(b.request['think'],False)
        self.assertEqual(b.request['keep_alive'],'30m')
        self.assertEqual(b.request['options']['num_ctx'],8192)

    def test_substituted_model(self):
        for model in ('qwen3:4b', 'unrelated', None):
            with self.assertRaises(ValueError):
                generate('x', Events(), opener=Backend([{'model': model, 'done': True}]))
