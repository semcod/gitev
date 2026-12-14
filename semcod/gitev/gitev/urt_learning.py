"""Read URTLog query exports and correlate explicit, content-bound learning records.
No execution authority; chain integrity is not evidence authenticity.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from .learning import record, summarize
from .recipe_learning import mine

URI = 'proc://gitev/experience/evaluate/v1'

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()

def correlate(rows, problem, environment):
    # Explicit event references, never infer causality from timestamps.
    index = {}; conflicts = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('event_id'), str):
            continue
        key = row['event_id']
        if key in index and index[key] != row: conflicts.add(key)
        index[key] = row
    records = []; examples = []; rejected = 0
    for key, row in sorted(index.items()):
        meta = row.get('metadata') or {}
        if not isinstance(meta, dict) or 'gitev_learning' not in meta: continue
        try:
            m = meta['gitev_learning']; refs = m['refs']; payload = m['payload']
            if key in conflicts or row.get('kind') != 'log' or row.get('stage') != 'completed' or row.get('status') != 'succeeded': raise ValueError()
            uri = row.get('uri'); uri = uri.get('raw') if isinstance(uri,dict) else uri
            if uri != URI or m['sha256'] != digest(payload): raise ValueError()
            if payload['problem'] != problem or payload['environment'] != environment: continue
            if set(refs) != {'decision','patch','sensor'} or len(set(refs.values())) != 3: raise ValueError()
            for role, ref in refs.items():
                event = index[ref]; data = event['metadata']['gitev_evidence']
                if ref in conflicts or ref == key or event.get('kind') != 'log' or event.get('stage') != 'completed' or event.get('status') != 'succeeded': raise ValueError()
                if data != {'role':role,'attempt_id':payload['attempt_id'],'payload_sha256':m['sha256']}: raise ValueError()
            rec = record(problem, environment, payload['strategy'], payload['before'], payload['after'], payload['duration_seconds'], payload['attempt_id'])
            records.append(rec)
            if rec['metadata']['experience']['passed'] and 'example' in payload:
                ex = payload['example']; examples.append({**ex,'id':payload['attempt_id']})
        except (KeyError, TypeError, ValueError, AttributeError): rejected += 1
    # Conflicting attempts cannot contribute training examples or ranking.
    by_attempt = {}; bad = set()
    for r in records:
        aid = r['metadata']['experience']['attempt_id']
        if aid in by_attempt and by_attempt[aid] != r: bad.add(aid)
        by_attempt[aid] = r
    try:
        candidates = mine([e for e in examples if e['id'] not in bad])
    except (ValueError, TypeError): candidates = []; rejected += 1
    return {'ranking':summarize([r for k,r in by_attempt.items() if k not in bad],problem,environment)['ranking'], 'recipe_candidates':candidates,'rejected':rejected,'conflicting_events':sorted(conflicts),'provenance':'urtlog_records_unverified_semantics','execution_authorized':False}

def query(state, principal, executable='urtlog'):
    # Use the installed native CLI, preserving its principal-based access control.
    args = [executable,'--state',str(state),'--principal',principal,'query','--source','gitev','--stage','completed']
    result = subprocess.run(args,check=True,capture_output=True,text=True,timeout=60)
    rows = json.loads(result.stdout)
    if not isinstance(rows,list): raise ValueError('expected URTLog query array')
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__); g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--state'); g.add_argument('--export'); p.add_argument('--principal'); p.add_argument('--problem',required=True); p.add_argument('--environment',required=True)
    a=p.parse_args()
    if a.state and not a.principal: p.error('--principal required with --state')
    rows=query(a.state,a.principal) if a.state else ([json.loads(line) for line in Path(a.export).read_text().splitlines() if line.strip()] if a.export.endswith('.jsonl') else json.loads(Path(a.export).read_text()))
    if not isinstance(rows,list): p.error('expected JSON array')
    print(json.dumps(correlate(rows,a.problem,a.environment),indent=2))

if __name__=='__main__': main()
