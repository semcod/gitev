import tempfile
import unittest
from pathlib import Path
from gitev.orchestrate import run

class Orchestration(unittest.TestCase):
    def test_paths(self):
        for mode,expected in [('dry','explicit_apply_required'),('det','probes_passed'),('stop','decision_blocked'),('escalate','probes_passed'),('budget','budget_or_strategies_exhausted')]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                healthy=False; calls=[]
                def probe(*a):
                    return {s:{'diff':{'changes':[{'before':'pass','after':'pass' if healthy or s=='target' else 'fail'}]}} for s in ('source','target')}
                def det(*a):
                    nonlocal healthy
                    healthy=True; return {'status':'probes_passed'}
                def decide(*a,**kw):
                    calls.append('d1'); return {'status':'blocked'} if mode=='stop' else {'status':'advisory','strategy':a[-1][0]}
                def patch(*a,**kw):
                    nonlocal healthy
                    calls.append(kw['model']); healthy=kw['model']=='qwen3:8b'; return {'status':'probes_passed' if healthy else 'repair_reverted'}
                r=run(d,'source','a.py','image','registry','root',apply=mode!='dry',old='a' if mode=='det' else None,new='b' if mode=='det' else None,budget=2 if mode=='budget' else 4,probe=probe,deterministic=det,decide=decide,patch=patch)
                self.assertEqual(r['status'],expected); self.assertFalse(r['publication_authorized'])
                if mode=='escalate': self.assertEqual(calls,['d1','qwen3:4b','d1','qwen3:8b'])
                if mode in ('dry','det'): self.assertEqual(calls,[])
