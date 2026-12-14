import unittest
from gitev.learning import record,summarize

class Learning(unittest.TestCase):
    def test_rank(self):
        a=record('import','py','deterministic',{'unit':'pass'},{'unit':'pass'},1,'a')
        b=record('import','py','qwen3:4b',{'unit':'pass'},{'unit':'fail'},2,'b')
        r=summarize([a,a,b],'import','py')
        self.assertEqual(r['ranking'][0]['strategy'],'deterministic')
        self.assertEqual(r['ranking'][0]['attempts'],1)
        self.assertFalse(r['execution_authorized'])
    def test_tamper(self):
        a=record('import','py','deterministic',{'unit':'pass'},{'unit':'fail'},1,'a')
        a['metadata']['experience']['passed']=True
        self.assertEqual(summarize([a],'import','py')['ranking'],[])
    def test_missing(self):
        with self.assertRaises(ValueError): record('import','py','deterministic',{'unit':'pass'},{},1,'a')
