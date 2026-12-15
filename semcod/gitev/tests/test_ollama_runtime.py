import io,json,tempfile,unittest,urllib.error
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
    def test_systemone_fallback(self):
        def run_so(choice):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d); root=p/'workspace'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
                (repo/'a.py').write_text('x=1'); body={'inventory':inventory(root)}
                reg=p/'registry.json'; reg.write_text(json.dumps(body|{'revision':digest(body)})); urls=[]
                def snap(status): return {'image':'python','probes':{'syntax':{'status':'pass'},'unit':{'status':status}}}
                class Backend:
                    def open(self,req,timeout):
                        urls.append(req.full_url)
                        if req.full_url.endswith('/api/chat'):
                            raise urllib.error.HTTPError(req.full_url,400,'Bad Request',{},io.BytesIO(b'{"error":"\\"d1:3b\\" does not support chat"}'))
                        assert req.full_url=='http://127.0.0.1:11434/v1/systemone'
                        payload=json.loads(req.data)
                        assert payload['questions']['strategy']['type']=='choice'
                        return io.BytesIO(json.dumps({'model':'d1:3b','answers':{'strategy':{'type':'choice','choice':choice}}}).encode())
                return select({'before':snap('pass'),'after':snap('fail')},reg,root,Events(p/'events','test'),['qwen3:4b','qwen3:8b'],budget=1,opener=Backend()),urls
        ok_res,urls=run_so('qwen3:4b')
        self.assertEqual(ok_res['status'],'advisory')
        self.assertEqual(ok_res['strategy'],'qwen3:4b')
        self.assertFalse(ok_res['execution_authorized'])
        self.assertEqual(urls,['http://127.0.0.1:11434/api/chat','http://127.0.0.1:11434/v1/systemone'])
        self.assertEqual(run_so('STOP')[0]['reason'],'MODEL_ABSTAINED')
        self.assertEqual(run_so('unknown')[0]['status'],'blocked')

    def test_systemone_qwen25_strategy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); root=p/'workspace'; repo=root/'org'/'repo'; repo.mkdir(parents=True)
            (repo/'a.py').write_text('x=1'); body={'inventory':inventory(root)}
            reg=p/'registry.json'; reg.write_text(json.dumps(body|{'revision':digest(body)}))
            def snap(status): return {'image':'python','probes':{'syntax':{'status':'pass'},'unit':{'status':status}}}
            class Backend:
                def open(self,req,timeout):
                    if req.full_url.endswith('/api/chat'):
                        raise urllib.error.HTTPError(req.full_url,502,'Bad Gateway',{},io.BytesIO(b'"d1:3b" does not support chat'))
                    return io.BytesIO(json.dumps({'model':'d1:3b','answers':{'strategy':{'type':'choice','choice':'qwen2.5-coder:3b'}}}).encode())
            res=select({'before':snap('pass'),'after':snap('fail')},reg,root,Events(p/'events','test'),['qwen2.5-coder:3b'],budget=1,opener=Backend())
            self.assertEqual(res['status'],'advisory')
            self.assertEqual(res['strategy'],'qwen2.5-coder:3b')
