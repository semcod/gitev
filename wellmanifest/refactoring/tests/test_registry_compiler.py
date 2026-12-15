import unittest
from registry_compiler import compile_registry, project

class RegistryTests(unittest.TestCase):
    def test_deterministic(self):
        a=compile_registry(); self.assertEqual(a,compile_registry()); self.assertEqual(len(a['operations']),65)
    def test_discovery_not_authority(self):
        r={'uri':'proc://org/repo/cli/a/v1','scope':'scope://github.com/org/repo','kind':'cli','label':'observe.scan','manifest':'pyproject.toml','source_sha256':'a'*64,'execution_allowed':True}
        a=compile_registry({'records':[r],'errors':[]}); self.assertFalse(a['discovered_providers'][0]['execution_allowed']); self.assertTrue(all(not x['providers'] for x in a['operations']))
        with self.assertRaises(ValueError): compile_registry({'records':[r,r],'errors':[]})
    def test_projection(self):
        a=compile_registry(); m=project(a,a['revision'],['observe.scan']); self.assertEqual(m['grammar'],'root ::= "0" | "STOP"'); self.assertFalse(m['execution_authorized'])
        with self.assertRaises(ValueError): project(a,'old',[])
        a['operations'][0]['execution_allowed']=True
        with self.assertRaises(ValueError): project(a,a['revision'],[])
    def test_errors(self):
        with self.assertRaises(ValueError): compile_registry({'records':[],'errors':['bad']})
