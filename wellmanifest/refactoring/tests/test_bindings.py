import unittest
from bindings import bind, receipt_projection
from registry_compiler import compile_registry, digest
from compiler import compile_plan

class Bindings(unittest.TestCase):
    def setUp(self):
        self.r=compile_registry({'records':[{'uri':'proc://semcod/demo/scan/v1','scope':'scope://github.com/semcod/demo','kind':'cli','label':'scan','manifest':'pyproject.toml','source_sha256':'a'*64}], 'errors':[]})
        self.rev=self.r['revision']
        self.p=compile_plan('REFACTOR Demo\nVERSION 2\nSCOPE scope://github.com/semcod/demo\nREGISTRY '+self.rev+'\nSTEP scan observe.scan WITH \'{"project":"semcod/demo"}\'\nEND')
        self.a={'observe.scan':{'uri':self.r['discovered_providers'][0]['uri'],'revision':self.rev,'contract_sha256':digest(next(o for o in self.r['operations'] if o['operation']=='observe.scan')),'provider_sha256':digest(self.r['discovered_providers'][0]),'evidence_ref':'urn:demo:evidence'}}
    def test_unbound(self):
        self.assertEqual(bind(self.r,self.p,{},self.rev)['steps'][0]['status'],'UNBOUND')
    def test_proposal(self):
        b=bind(self.r,self.p,self.a,self.rev)
        self.assertFalse(b['execution_authorized']); self.assertEqual(b['steps'][0]['status'],'PROPOSED_BINDING')
    def test_stale(self):
        with self.assertRaises(ValueError): bind(self.r,self.p,self.a,'b'*64)
    def test_provider_drift(self):
        self.a['observe.scan']['provider_sha256']='bad'
        with self.assertRaises(ValueError): bind(self.r,self.p,self.a,self.rev)
    def test_receipt(self):
        b=bind(self.r,self.p,self.a,self.rev)
        r={'binding_sha256':b['binding_sha256'],'step':'scan','uri':self.a['observe.scan']['uri'],'plan_event_id':'p','log_event_id':'l'}
        self.assertFalse(receipt_projection(b,'scan',r)['verified'])
        r['step']='other'
        with self.assertRaises(ValueError): receipt_projection(b,'scan',r)
