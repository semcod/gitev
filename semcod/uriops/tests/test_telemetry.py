import unittest
from contextlib import contextmanager
from uriops.api import dispatch_logged
from uriops.telemetry import record_call
class Client:
    records=[]
    def __init__(self,state,source): self.source=source
    def __enter__(self): return self
    def __exit__(self,*args): pass
    @contextmanager
    def span(self,uri,**kwargs):
        self.records.append((uri,kwargs)); yield self
    def commit_output(self,urn,value): self.records.append((urn,value))
class TestTelemetry(unittest.TestCase):
    def test_receipt(self):
        Client.records.clear()
        result=dispatch_logged('uriops://registry/list',{},state='unused',principal='tester',client_factory=Client)
        self.assertFalse(result['authorized']); self.assertEqual(len(Client.records),2)
        self.assertEqual(Client.records[0][0],'proc://uriops/registry/list/v1')
    def test_failure(self):
        Client.records.clear()
        def fail(): raise RuntimeError('failure')
        with self.assertRaises(RuntimeError): record_call('unused','proc://uriops/test/run/v1',{},fail,principal='tester',client_factory=Client)
        self.assertEqual(len(Client.records),1)
    def test_principal(self):
        with self.assertRaises(ValueError): record_call('unused','proc://uriops/test/run/v1',{},lambda:None,principal='',client_factory=Client)
