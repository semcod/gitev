import unittest
from gitev.recipe_learning import mine

def example(i,split):
    return dict(id=str(i),old_module='old.core',new_module='new.core',before=f'from old.core import parse as p{i}\n',after=f'from new.core import parse as p{i}\n',split=split)

class RecipeTests(unittest.TestCase):
    def test_candidate(self):
        r=mine([example(1,'train'),example(2,'train'),example(3,'holdout')])[0]
        self.assertEqual(r['status'],'replay_candidate'); self.assertFalse(r['execution_authorized'])
    def test_leakage(self):
        a=example(1,'train'); b=dict(a,id='3',split='holdout')
        self.assertEqual(mine([a,example(2,'train'),b])[0]['independent_holdout_cases'],0)
    def test_failure(self):
        a=example(3,'holdout'); a['after']='wrong'
        self.assertEqual(mine([example(1,'train'),example(2,'train'),a])[0]['failed_examples'],['3'])
    def test_conflict(self):
        a=example(1,'train')
        with self.assertRaises(ValueError): mine([a,dict(a,after='wrong')])
