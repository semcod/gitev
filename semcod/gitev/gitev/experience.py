"""Read-only projection of authorized, exported URIBus records.
Never treats transport success as successful refactoring.
"""
from collections import defaultdict
from math import isfinite

URI = 'proc://gitev/experience/evaluate/v1'

def rank(records, problem, environment):
    groups = defaultdict(list)
    seen = {}
    conflicts = set()
    for r in records:
        if r.get('kind') != 'log' or r.get('stage') != 'completed' or r.get('status') != 'succeeded':
            continue
        uri = r.get('uri')
        if isinstance(uri, dict): uri = uri.get('raw')
        if uri != URI: continue
        m = r.get('metadata', {}).get('experience')
        if not isinstance(m, dict) or m.get('schema') != 'gitev.experience/v1': continue
        if m.get('problem') != problem or m.get('environment') != environment: continue
        if m.get('verified') is not True or type(m.get('passed')) is not bool: continue
        if not all(isinstance(m.get(k), str) and m[k] for k in ('attempt_id','strategy','evidence_urn')): continue
        if not m['evidence_urn'].startswith('urn:'): continue
        duration = m.get('duration_seconds')
        if type(duration) not in (int,float) or not isfinite(duration) or duration < 0: continue
        key = m['attempt_id']
        if key in seen and seen[key] != m: conflicts.add(key)
        seen[key] = m
    for key,m in seen.items():
        if key not in conflicts: groups[m['strategy']].append(m)
    rows = []
    for strategy, attempts in groups.items():
        n = len(attempts); s = sum(a['passed'] for a in attempts)
        rows.append(dict(strategy=strategy, attempts=n, successes=s, failures=n-s,
                         estimated_success=(s+1)/(n+2), mean_seconds=sum(a['duration_seconds'] for a in attempts)/n,
                         evidence_urns=sorted({a['evidence_urn'] for a in attempts}), authorized=False))
    return sorted(rows,key=lambda r:(-r['estimated_success'],r['mean_seconds'],r['strategy']))

def from_exports(paths, problem, environment):
    from uribus.records import read_records
    return rank(read_records(paths), problem, environment)

def main():
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',action='append',required=True)
    p.add_argument('--problem',required=True); p.add_argument('--environment',required=True)
    a=p.parse_args(); print(json.dumps(from_exports(a.path,a.problem,a.environment),indent=2))
