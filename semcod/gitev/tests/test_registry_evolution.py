import unittest
from gitev.registry_evolution import generate, project

class EvolutionTest(unittest.TestCase):
    def report(self):
        return {'status':'static_worktree_candidate','recipe':{'recipe':{'operation':'refactor.rewrite_import','arguments':{'old_module':'old.core','new_module':'new.core'},'required_runtime_arguments':['source']}},'cases':[{'passed':True,'rewrites':1},{'passed':True,'rewrites':0}]}
    def test_determinism(self):
        r=self.report(); a=generate([r]); self.assertEqual(a,generate([r,r])); self.assertFalse(a['entries'][0]['execution_authorized']); self.assertIn('STOP',project(a,a['revision'])['grammar'])
    def test_stale(self):
        a=generate([self.report()]); b=generate([])
        with self.assertRaises(ValueError): project(b,a['revision'])
        a['entries'].clear()
        with self.assertRaises(ValueError): project(a,a['revision'])
    def test_rejected(self):
        r=self.report(); r['status']='rejected'; self.assertEqual(generate([r])['entries'],[])
        r['status']='static_worktree_candidate'; r['cases'][0]['passed']=False
        with self.assertRaises(ValueError): generate([r])
