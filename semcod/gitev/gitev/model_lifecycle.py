"""Advisory keep-alive planning for dependency-aware model batches."""
import argparse
import json
from pathlib import Path


def plan(batches, *, active=(), owned=(), warm=(), idle_seconds=60, max_keep=300):
    if type(idle_seconds) is not int or type(max_keep) is not int or not 0 <= idle_seconds <= max_keep <= 3600:
        raise ValueError('invalid retention limits')
    active, owned, warm = set(active), set(owned), set(warm)
    models = []
    for batch in batches:
        model = batch['model']
        if not isinstance(model, str) or not model or not batch['jobs'] or any(j['model'] != model for j in batch['jobs']):
            raise ValueError('invalid batch')
        models.append(model)
    steps = []
    for i, model in enumerate(models):
        next_use = next((j-i for j in range(i+1,len(models)) if models[j]==model), None)
        protected = model in active or model not in owned
        keep = None if protected else (min(max_keep, idle_seconds*next_use) if next_use is not None else 0)
        steps.append(dict(batch=i, model=model, keep_alive_seconds=keep, next_use_batches=next_use,
                          protected=protected, initially_warm=model in warm, action='preserve' if protected else 'retain' if keep else 'release_after_completion'))
    return dict(schema='gitev.model-lifecycle.v1', steps=steps, execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--batches',required=True)
    for name in ('active','owned','warm'): p.add_argument('--'+name,action='append',default=[])
    p.add_argument('--idle-seconds',type=int,default=60)
    p.add_argument('--max-keep',type=int,default=300)
    a=p.parse_args()
    print(json.dumps(plan(json.loads(Path(a.batches).read_text())['batches'],active=a.active,owned=a.owned,warm=a.warm,idle_seconds=a.idle_seconds,max_keep=a.max_keep),indent=2))

if __name__=='__main__': main()
