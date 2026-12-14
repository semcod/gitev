"""Read-only projection of Grapholog workspace JSON exports."""
import json
from pathlib import Path


def project_graph(graph, projects, planned):
    if graph.get('schema') != 'grapholog.graph.v1' or not graph.get('snapshot_id'):
        raise ValueError('Unsupported Grapholog export')
    nodes = {n['id']: n for n in graph['nodes']}
    ids = []
    for label in projects:
        matches = [n['id'] for n in nodes.values() if n['kind']=='project' and n['label']==label]
        if len(matches)!=1: raise ValueError('Missing or ambiguous project: '+label)
        ids.append(matches[0])
    if len(set(ids))!=2: raise ValueError('Distinct projects required')
    selected = {n['id'] for n in nodes.values() if n['kind']=='symbol' and n['project_id']==ids[0] and n['path']+'::'+n['symbol']['qualname'] in planned}
    hints=[{},{}]; evidence=[]
    for e in graph['edges']:
        if e['kind'] not in ('calls','imports'): continue
        a,b=nodes.get(e['source'],{}),nodes.get(e['target'],{})
        if e['source'] not in selected and e['target'] not in selected: continue
        other=b if e['source'] in selected else a
        evidence.append(e['id'])
        if other.get('project_id') in ids and 'path' in other:
            side=ids.index(other['project_id'])
            hints[side].setdefault(other['path'],set()).add(e['kind'])
    return {'snapshot_id':graph['snapshot_id'],'reference_hints':[{k:sorted(v) for k,v in h.items()} for h in hints], 'edge_ids':sorted(set(evidence)), 'selected_count':len(selected),'complete':False,'execution_authorized':False}


def attach(frame, path, projects, planned):
    projection=project_graph(json.loads(Path(path).read_text()),projects,planned)
    frame['grapholog']=projection
    # Export is historical evidence, never silently replace live hints.
    return frame
