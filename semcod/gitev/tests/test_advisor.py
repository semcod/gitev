import unittest
from gitev.advisor import advise, repair_order
class Fake:
    def __init__(self, risk='1', proceed='true'): self.risk=risk; self.proceed=proceed
    def decide_choice_questions(self,ctx,params):
        a={'strategy':'deterministic','risk':self.risk,'proceed':self.proceed}
        return dict(status='proposed',advisory_only=True,execution_allowed=False,executed=False,answers=a,probabilities={q['id']:{o:float(o==a[q['id']]) for o in q['options']} for q in params['questions']},decision_event_id='d1-test')
class TestAdvisor(unittest.TestCase):
    def test_advisory(self):
        r=advise([], 'import','py311',Fake(),None)
        self.assertEqual(r['status'],'advisory'); self.assertFalse(r['authorized']); self.assertEqual(repair_order(r)[-1],'qwen3:8b')
    def test_risk(self): self.assertEqual(advise([], 'import','py311',Fake(risk='4'),None)['status'],'blocked')
    def test_negation(self): self.assertEqual(advise([], 'import','py311',Fake(proceed='false'),None)['status'],'blocked')
    def test_invalid(self): self.assertEqual(advise([], 'import','py311',object(),None)['status'],'blocked')
