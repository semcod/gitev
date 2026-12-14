"""Deterministic advisory placement of read-only mesh jobs."""
import argparse
import json
from pathlib import Path
from .mesh_analysis import digest


def schedule(jobs, workers, epoch, now, max_age=60):
    if not epoch or max_age <= 0:
        raise ValueError('invalid epoch or age')
    pool = {}
    for w in workers:
        name = w['id']
        if not name or name in pool:
            raise ValueError('duplicate or empty worker id')
        for k in ('slots', 'busy', 'ram_mb'):
            if type(w[k]) is not int or w[k] < 0:
                raise ValueError('invalid capacity')
        if w['busy'] > w['slots']:
            raise ValueError('invalid occupancy')
        pool[name] = dict(w)
    assignments, pending = [], []
    seen = set()
    for j in sorted(jobs, key=lambda x: x['job_id']):
        body = {k:j[k] for k in ('project','commit','operation')}
        if j['job_id'] != digest(body) or j['job_id'] in seen:
            raise ValueError('invalid or duplicate job')
        seen.add(j['job_id'])
        eligible = [w for w in pool.values() if w['epoch'] == epoch
                    and 0 <= now-w['observed_at'] <= max_age
                    and j['operation'] == 'proc://gitev/history/analyze/v1'
                    and j['operation'] in w['operations']
                    and w['repositories'].get(j['project']) == j['commit']
                    and w['busy'] < w['slots'] and w['ram_mb'] >= 512]
        if not eligible:
            pending.append(j['job_id']); continue
        w = min(eligible, key=lambda w: (w['busy']/w['slots'], -w['ram_mb'], w['id']))
        assignments.append({'job_id':j['job_id'], 'worker':w['id'], 'operation':j['operation']})
        w['busy'] += 1
        w['ram_mb'] -= 512
    return dict(schema='gitev.placement.v1', epoch=epoch, assignments=assignments,
                pending=pending, execution_authorized=False, authenticated=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('jobs','workers','epoch'): p.add_argument('--'+key, required=True)
    p.add_argument('--now', type=int, required=True)
    p.add_argument('--max-age', type=int, default=60)
    a=p.parse_args()
    print(json.dumps(schedule(json.loads(Path(a.jobs).read_text()), json.loads(Path(a.workers).read_text()), a.epoch, a.now, a.max_age), indent=2))

if __name__ == '__main__': main()
