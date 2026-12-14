"""Read-only migration scheduling with conservative repository conflict barriers."""
import argparse
import hashlib
import json
import re
from pathlib import Path


from .fingerprints import digest_json_compact as digest


def schedule(plan, graph, projects):
    if plan.get('schema') != 'wellmanifest.refactoring/plan/v1' or plan.get('version') != 2:
        raise ValueError('typed plan required')
    if graph.get('schema') != 'grapholog.graph.v1' or not graph.get('snapshot_id'):
        raise ValueError('graph snapshot required')
    if not re.fullmatch('[a-f0-9]{64}', plan.get('registry_revision','')):
        raise ValueError('registry revision required')
    nodes = {n['id']: n for n in graph['nodes']}
    if len(nodes) != len(graph['nodes']): raise ValueError('duplicate graph node')
    labels = {n['id']: n['label'] for n in nodes.values() if n['kind']=='project'}
    if len(set(labels.values())) != len(labels): raise ValueError('ambiguous project labels')
    steps = {}
    for s in plan['steps']:
        if s['id'] in steps: raise ValueError('duplicate step')
        if s.get('execution_authorized') is not False: raise ValueError('inert plan required')
        steps[s['id']] = s
    deps = {k:set(s['after']) for k,s in steps.items()}
    if any(not d <= steps.keys() for d in deps.values()): raise ValueError('unknown prerequisite')
    remaining=set(steps); waves=[]; done=set(); impacts={}
    for k,s in steps.items():
        args=s['arguments']; touched=set()
        for field in ('source','target','project','target_project'):
            if field in args:
                parts=args[field].split('/')
                if any(p in ('','.','..') for p in parts) or '\\' in args[field]: raise ValueError('invalid path')
                touched.add('/'.join(parts[:2]))
        if not touched or not touched <= set(projects): raise ValueError('project outside sandbox')
        consumers=set(); evidence=[]; blockers=[]
        if s['operation'] in ('refactor.extract_function','refactor.move_symbol'):
            src=args['source'].split('/',2); label='/'.join(src[:2]); path=src[2]
            matches=[n['id'] for n in nodes.values() if n['kind']=='symbol' and labels.get(n.get('project_id'))==label and n.get('path')==path and n.get('symbol',{}).get('qualname')==args['symbol']]
            if len(matches)!=1: blockers.append('SYMBOL_UNRESOLVED')
            else:
                for e in graph['edges']:
                    if e['kind'] not in ('calls','imports') or e['target']!=matches[0]: continue
                    n=nodes.get(e['source'],{}); consumer=labels.get(n.get('project_id'))
                    if consumer is None: blockers.append('UNRESOLVED_CONSUMER')
                    else: consumers.add(consumer)
                    evidence.append(e['id'])
            if consumers-set(projects): blockers.append('CONSUMER_OUTSIDE_SANDBOX')
        impacts[k]={'projects':sorted(touched|consumers),'consumers':sorted(consumers),'edge_ids':sorted(set(evidence)), 'blockers':sorted(set(blockers))}
    while remaining:
        ready=sorted(k for k in remaining if deps[k]<=done)
        if not ready: raise ValueError('cyclic plan')
        wave=[]; occupied=set()
        for k in ready:
            touched=set(impacts[k]['projects'])
            # Mutations and unknown operations are global barriers; only observations may overlap.
            read=steps[k]['operation'].startswith('observe.')
            if wave and (not read or any(not steps[x]['operation'].startswith('observe.') for x in wave) or touched & occupied): continue
            wave.append(k); occupied.update(touched)
        waves.append({'steps':wave,'refresh_required_after':any(steps[k]['operation'].startswith(('refactor.','repair.','recovery.')) for k in wave)})
        done.update(wave); remaining.difference_update(wave)
    result={'schema':'gitev.migration-schedule/v1','plan_sha256':digest(plan),'graph_sha256':digest(graph),'snapshot_id':graph['snapshot_id'],'registry_revision':plan['registry_revision'],'waves':waves,'impacts':impacts,'graph_complete':False,'execution_authorized':False}
    result['schedule_sha256']=digest(result)
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','graph','manifest'): p.add_argument('--'+name,required=True)
    a=p.parse_args(argv)
    load=lambda path:json.loads(Path(path).read_text())
    print(json.dumps(schedule(load(a.plan),load(a.graph),load(a.manifest)),indent=2))

if __name__=='__main__': main()
