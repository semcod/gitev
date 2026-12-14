"""Deterministic dependency-aware advisory model batches."""
import argparse
import json
from pathlib import Path


def plan(jobs, max_batch=8, warm_models=()):
    if type(max_batch) is not int or max_batch < 1:
        raise ValueError('invalid batch limit')
    pending = {}
    for job in jobs:
        ident, model = job['id'], job['model']
        deps = job.get('depends_on', [])
        if not isinstance(ident, str) or not ident or ident in pending or not isinstance(model, str) or not model:
            raise ValueError('invalid job identity')
        if not isinstance(deps, list) or any(not isinstance(d, str) for d in deps) or len(set(deps)) != len(deps):
            raise ValueError('invalid dependencies')
        pending[ident] = job
    if any(set(j.get('depends_on', [])) - pending.keys() for j in pending.values()):
        raise ValueError('unknown dependency')
    done, batches, previous = set(), [], None
    warm = set(warm_models)
    while pending:
        groups = {}
        for ident, job in sorted(pending.items()):
            if set(job.get('depends_on', [])) <= done:
                groups.setdefault(job['model'], []).append(ident)
        if not groups:
            raise ValueError('dependency cycle')
        model = min(groups, key=lambda m: (m != previous, m not in warm, -len(groups[m]), m))
        ids = groups[model][:max_batch]
        batches.append(dict(model=model, jobs=[pending.pop(i) for i in ids]))
        done.update(ids)
        previous = model
    return dict(schema='gitev.model-batches.v1', batches=batches,
                model_switches=sum(a['model'] != b['model'] for a,b in zip(batches,batches[1:])),
                execution_authorized=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs', required=True)
    p.add_argument('--max-batch', type=int, default=8)
    p.add_argument('--warm-model', action='append', default=[])
    a = p.parse_args()
    print(json.dumps(plan(json.loads(Path(a.jobs).read_text()), a.max_batch, a.warm_model), indent=2))

if __name__ == '__main__':
    main()
