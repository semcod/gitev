import unittest
from gitev.recipe_reuse import propose
from gitev.registry_evolution import generate

class ReuseTest(unittest.TestCase):
    def setUp(self):
        self.r=generate([{'status':'static_worktree_candidate','recipe':{'recipe':{'operation':'refactor.rewrite_import','arguments':{'old_module':'old.core','new_module':'new.core'}}},'cases':[{'passed':True,'rewrites':1},{'passed':True,'rewrites':0}]}])
        self.d={'diff':{'changes':[{'before':'pass','after':'fail','classification':'regression'}]}}
    def call(self,text='from old.core import parse\n',new='new.core'):
        return propose(self.r,self.r['revision'],text,self.d,'old.core',new)
    def test_match(self):
        r=self.call(); self.assertEqual(r['status'],'advisory_match'); self.assertFalse(r['execution_authorized']); self.assertEqual(r['candidates'][0]['rewrites'],1)
    def test_scope(self):
        self.assertEqual(self.call(new='other.core')['status'],'no_match'); self.assertEqual(self.call('from other import parse\n')['status'],'no_match')
    def test_evidence(self):
        self.d={}; self.assertEqual(self.call()['status'],'blocked_evidence')
    def test_stale(self):
        with self.assertRaises(ValueError): propose(self.r,'stale','',self.d,'old.core','new.core')
