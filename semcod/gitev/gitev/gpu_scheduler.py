"""Advisory GPU placement using explicit per-model memory budgets."""
import argparse
import csv
import json
from pathlib import Path


def devices(raw):
    result = {}
    for row in csv.reader((raw or '').splitlines(), skipinitialspace=True):
        if len(row) != 4:
            raise ValueError('invalid GPU observation')
        index, name, total, free = row
        total, free = int(total), int(free)
        if index in result or not 0 <= free <= total:
            raise ValueError('invalid GPU capacity')
        result[index] = dict(name=name, total_mib=total, free_mib=free)
    return result


def models(raw):
    lines = (raw or '').splitlines()
    if not lines or not lines[0].startswith('NAME '):
        return set()
    return {line.split()[0] for line in lines[1:] if line.strip()}


def schedule(jobs, workers, epoch, now, max_age=60):
    if not epoch or max_age <= 0:
        raise ValueError('invalid epoch or age')
    pool = {}
    seen_workers = set()
    for w in workers:
        if w['id'] in seen_workers:
            raise ValueError('duplicate worker')
        seen_workers.add(w['id'])
        if w['epoch'] != epoch or not 0 <= now-w['observed_at'] <= max_age:
            continue
        try:
            gpu = devices(w.get('gpu_observation'))
        except (ValueError, TypeError):
            continue
        pool[w['id']] = (gpu, models(w.get('ollama_observation')), max(0, w['slots']-w['busy']), models(w.get('ollama_loaded_observation')))
    assignments, pending, seen = [], [], set()
    for j in sorted(jobs, key=lambda j:j['id']):
        need = j['required_mib']
        if j['id'] in seen or type(need) is not int or need <= 0 or not j['model']:
            raise ValueError('invalid or duplicate model job')
        seen.add(j['id'])
        options = [(j['model'] not in loaded, d['free_mib']-need, host, idx) for host,(gpu, available, slots, loaded) in pool.items()
                   for idx,d in gpu.items() if slots and j['model'] in available and d['free_mib'] >= need]
        if not options:
            pending.append(j['id']); continue
        cold,_,host,idx = min(options)
        gpu, available, slots, loaded = pool[host]
        gpu[idx]['free_mib'] -= need
        pool[host] = (gpu, available, slots-1, loaded)
        assignments.append(dict(job_id=j['id'], worker=host, gpu_index=idx, model=j['model'], reserved_mib=need, host_model_loaded=not cold))
    return dict(schema='gitev.gpu-placement.v1', epoch=epoch, assignments=assignments, pending=pending,
                execution_authorized=False, authenticated=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('jobs','workers','epoch'): p.add_argument('--'+k,required=True)
    p.add_argument('--now',type=int,required=True)
    p.add_argument('--max-age',type=int,default=60)
    a=p.parse_args()
    print(json.dumps(schedule(json.loads(Path(a.jobs).read_text()),json.loads(Path(a.workers).read_text()),a.epoch,a.now,a.max_age),indent=2))

if __name__=='__main__': main()
