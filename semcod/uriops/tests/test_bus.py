import unittest
from uriops.bus import call
class Store:
    def __init__(self,state): pass
    def close(self): pass
class Bus:
    def __init__(self,store): pass
    def close(self): pass
    def register_handler(self,uri,handler,allowed_roles):
        self.handler=handler
        assert allowed_roles==('reader',)
    def call(self,uri,args,**kwargs):
        assert set(args)=={'input_sha256'}
        return {'result':self.handler(args,None),'plan_event_id':'p','log_event_id':'l'}
class Broken(Bus):
    def call(self,*args,**kwargs): return {}
class Tests(unittest.TestCase):
    def test_receipt(self):
        r=call('uriops://registry/list',{},state='unused',principal='local:test',runtime=(Bus,Store))
        self.assertEqual(r['plan_event_id'],'p'); self.assertFalse(r['result']['authorized'])
    def test_missing_receipt(self):
        with self.assertRaises(RuntimeError): call('uriops://registry/list',{},state='unused',principal='test',runtime=(Broken,Store))
    def test_unknown(self):
        with self.assertRaises(ValueError): call('uriops://git/execute',{},state='unused',principal='test',runtime=(Bus,Store))
