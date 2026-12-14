import io,json,tempfile,unittest
from pathlib import Path
from gitev.ollama_runtime import select
from gitev.live import Events
from uriops.epoch import inventory
from uriops.discovery import digest

class OllamaTests(unittest.TestCase):
    def case(self,choice='deterministic',drift=False,budget=1,regression=True):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); root=p/'workspace'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
            code=repo/'a.py'; code.write_text('x=1'); body={'inventory':inventory(root)}
            reg=p/'registry.json'; reg.write_text(json.dumps(body|{'revision':digest(body)})); calls=[]
            def snap(status): return {'image':'python','probes':{'syntax':{'status':'pass'},'unit':{'status':status}}}
            class Backend:
                def open(self,req,timeout):
                    calls.append(json.loads(req.data)); assert req.full_url=='http://127.0.0.1:11434/api/chat'
                    if drift: code.write_text('x=2')
                    return io.BytesIO(json.dumps({'done':True,'message':{'content':json.dumps({'strategy':choice})}}).encode())
            r=select({'before':snap('pass'),'after':snap('fail' if regression else 'pass')},reg,root,Events(p/'events','test'),['deterministic'],budget=budget,opener=Backend())
            self.assertFalse(r['execution_authorized']); return r,calls
    def test_choice(self):
        r,c=self.case(); self.assertEqual(r['status'],'advisory'); self.assertIsNone(r['decision_event_id']); self.assertEqual(c[0]['format']['properties']['strategy']['enum'],['deterministic','STOP'])
    def test_invalid(self): self.assertEqual(self.case('qwen3:8b')[0]['status'],'blocked')
    def test_stop(self): self.assertEqual(self.case('STOP')[0]['reason'],'MODEL_ABSTAINED')
    def test_drift(self): self.assertEqual(self.case(drift=True)[0]['status'],'blocked')
    def test_budget(self): self.assertEqual(self.case(budget=0)[1],[])
    def test_stable(self): self.assertEqual(self.case(regression=False)[1],[])
