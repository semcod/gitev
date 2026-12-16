"""Bounded advisory metrics from typed local events, not authenticated receipts."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .decision import MODEL
from .stream import MODELS

# Older event logs may still contain measurements from D1 3B.
_MEASURED_MODELS = (MODEL, 'd1:3b', *MODELS)


class Metrics:
    def __init__(self):
        self.counts = Counter()
        self.calls = {}
        self.overflow = False
    def accept(self, e):
        kind = e.get('kind')
        if kind in ('REPAIR_STARTED','PATCH_APPLIED','ROLLBACK_COMPLETED','VALIDATION_PASSED','REGRESSION_DETECTED'):
            self.counts[kind] += 1
        if kind not in ('MODEL_CALL_STARTED','MODEL_CALL_FINISHED'): return
        cid, model = e.get('call_id'), e.get('model')
        if not isinstance(cid,str) or not cid or model not in _MEASURED_MODELS: return
        if cid not in self.calls:
            if len(self.calls)>=10000:
                self.overflow=True; return
            self.calls[cid] = {}
        call=self.calls[cid]
        if kind=='MODEL_CALL_STARTED': call['started']=True
        else:
            call['finished']=True
            for key in ('eval_count','prompt_eval_count','total_duration'):
                v=e.get(key)
                if type(v) is int and v>=0: call[key]=v
        call['model']=model
        call['provenance']=e.get('provenance','unknown')
    def report(self):
        groups={}
        for model in _MEASURED_MODELS:
            rows=[c for c in self.calls.values() if c['model']==model and c['provenance']=='local_http']
            finished=[c for c in rows if c.get('finished')]
            groups[model]={'started':sum(bool(c.get('started')) for c in rows),'finished':len(finished)}
            for k in ('eval_count','prompt_eval_count','total_duration'):
                groups[model][k]=sum(c[k] for c in finished) if finished and all(k in c for c in finished) else None
        return {'models':groups,'event_counts':dict(self.counts),'overflow':self.overflow,'provenance':'local_events_not_authenticated','llm_avoidance_rate':None,'verified_success_rate':None}
    def rows(self):
        r=self.report(); yield 'LOCAL TELEMETRY | not authenticated'
        for model,m in r['models'].items():
            yield f"{model}: started={m['started']} finished={m['finished']} output tokens={m['eval_count'] if m['eval_count'] is not None else 'N/A'}"
        for k,v in sorted(r['event_counts'].items()): yield f'{k}: {v}'
        yield 'LLM avoidance / verified success: N/A (no complete attempt ledger)'
        if self.overflow: yield 'WARNING: call capacity exceeded'

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--events',required=True); p.add_argument('--trace',required=True); a=p.parse_args()
    m=Metrics()
    with Path(a.events).open() as f:
        for line in f:
            try: e=json.loads(line)
            except ValueError: continue
            if isinstance(e,dict) and e.get('trace_id')==a.trace: m.accept(e)
    print(json.dumps(m.report(),indent=2))
if __name__=='__main__': main()
