import json
import tempfile
import unittest
from pathlib import Path
from gitev.decision_bridge import propose
from gitev.live import Events
from uriops.epoch import inventory
from uriops.discovery import digest

class BridgeTests(unittest.TestCase):
    def run_case(self, *, drift=False, budget=True, regression=True):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); root=p/'workspace'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
            code=repo/'a.py'; code.write_text('x=1')
            body={'inventory':inventory(root)}; registry=p/'registry.json'; registry.write_text(json.dumps(body|{'revision':digest(body)}))
            def snap(status): return {'image':'python','probes':{'syntax':{'status':'pass'},'unit':{'status':status}}}
            calls=[]
            class Backend:
                def decide_choice_questions(self,ctx,payload):
                    calls.append(payload)
                    if drift: code.write_text('x=2')
                    answers={'strategy':'deterministic','proceed':'true','risk':'1'}
                    return dict(status='proposed',advisory_only=True,execution_allowed=False,executed=False,answers=answers,probabilities={q['id']:{o:float(o==answers[q['id']]) for o in q['options']} for q in payload['questions']},decision_event_id='test')
            result=propose({'before':snap('pass'),'after':snap('fail' if regression else 'pass')},registry_path=registry,root=root,advisor=Backend(),context=None,events=Events(p/'events','test'),strategies=['deterministic'],budget_available=budget)
            self.assertFalse(result['execution_authorized'])
            return result,calls
    def test_advisory(self):
        r,c=self.run_case(); self.assertEqual(r['status'],'advisory'); self.assertIn('sensor_evidence',c[0]['state']); self.assertNotIn('qwen3:4b',c[0]['questions'][0]['options'])
    def test_drift(self): self.assertEqual(self.run_case(drift=True)[0]['status'],'blocked')
    def test_budget(self): self.assertEqual(self.run_case(budget=False)[1],[])
    def test_stable(self): self.assertEqual(self.run_case(regression=False)[1],[])
