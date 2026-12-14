import unittest
from conditions import check, requirements, project
from compiler import compile_plan
from pathlib import Path
class Conditions(unittest.TestCase):
    def setUp(self):
        self.plan=compile_plan(Path('examples/typed.refactor').read_text()); self.rev=self.plan['registry_revision']; self.step=self.plan['steps'][0]
    def test_missing(self):
        self.assertEqual(check(self.step,{},self.rev)['status'],'BLOCKED')
    def test_claims(self):
        e={k:{'status':'PASS','revision':self.rev,'step':self.step['id'],'ref':'urn:demo:1'} for k in requirements(self.step['operation'])['pre']}
        r=check(self.step,e,self.rev); self.assertEqual(r['status'],'CLAIMS_COMPLETE'); self.assertFalse(r['execution_authorized']); self.assertFalse(r['evidence_verified'])
        self.assertEqual(check(self.step,e,'other')['status'],'BLOCKED')
        self.assertEqual(len(project(self.plan,[],{self.step['operation']},self.rev,{self.step['id']:e})['candidates']),1)
    def test_empty_menu(self):
        self.assertEqual(project(self.plan,[],{self.step['operation']},self.rev,{})['candidates'],[])
