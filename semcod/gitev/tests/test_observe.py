import unittest
from gitev.observe import ObservedAdvisor, observed_advise
class Events:
    def __init__(self): self.rows=[]
    def emit(self,p,m): self.rows.append((p,m))
class Backend:
    def decide_choice_questions(self,context,payload):
        return {'status':'blocked','answers':{'strategy':'STOP_SECRET','risk':'1'},'secret':'SECRET'}
class TestObserve(unittest.TestCase):
    def test_projection(self):
        e=Events(); b=ObservedAdvisor(Backend(),e)
        r=b.decide_choice_questions('SECRET',{'questions':[{'id':'strategy','options':['deterministic','SECRET']}]})
        self.assertEqual(r['secret'],'SECRET'); self.assertNotIn('SECRET',str(e.rows)); self.assertIn('deterministic',str(e.rows))
    def test_gate(self):
        e=Events(); r=observed_advise([], 'import','py311',Backend(),None,e)
        self.assertFalse(r['authorized']); self.assertIn(('policy','Local advisor gate: BLOCKED'),e.rows)
    def test_error(self):
        class Bad:
            def decide_choice_questions(self,*a): raise OSError('SECRET')
        e=Events()
        with self.assertRaises(OSError): ObservedAdvisor(Bad(),e).decide_choice_questions(None,{'questions':[]})
        self.assertNotIn('SECRET',str(e.rows)); self.assertIn('ERROR',str(e.rows))
