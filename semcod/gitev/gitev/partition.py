"""Conservative architecture hypotheses from Grapholog and GitEv history."""
import argparse
import json
from pathlib import Path
from collections import defaultdict


def partition(graph, history, threshold=0.5):
    if graph.get('schema') != 'grapholog.graph.v1' or not graph.get('snapshot_id'):
        raise ValueError('unsupported graph')
    if not 0 < threshold <= 1:
        raise ValueError('invalid threshold')
    nodes = {n['id']: n for n in graph['nodes']}
    if len(nodes) != len(graph['nodes']):
        raise ValueError('duplicate node')
    symbols = {}
    for key,n in nodes.items():
        if n['kind'] == 'symbol':
            project = nodes[n['project_id']]['label']
            symbols[key] = project+'/'+n['path']+'::'+n['symbol']['qualname']
    if len(set(symbols.values())) != len(symbols):
        raise ValueError('ambiguous symbol identities')
    reverse = {v:k for k,v in symbols.items()}
    hot = {r['entity']:r for r in history['hotspots']}
    links = set()
    for e in graph['edges']:
        if e['source'] not in nodes or e['target'] not in nodes:
            raise ValueError('dangling graph edge')
        if e['kind'] in ('calls','imports') and e['source'] != e['target']:
            links.add((e['source'],e['target']))
    adjacency = defaultdict(set)
    for a,b in links:
        if a in symbols and b in symbols:
            adjacency[a].add(b); adjacency[b].add(a)
    # Require both structural adjacency and historical co-change similarity.
    strong = defaultdict(set)
    for a in sorted(symbols):
        ca = set(hot.get(symbols[a],{}).get('commits',[]))
        for b in adjacency[a]:
            if nodes[a]['project_id'] != nodes[b]['project_id']:
                continue
            cb = set(hot.get(symbols[b],{}).get('commits',[]))
            if ca and cb and len(ca & cb)/len(ca | cb) >= threshold:
                strong[a].add(b); strong[b].add(a)
    seen=set(); candidates=[]
    for start in sorted(strong):
        if start in seen: continue
        group=set(); stack=[start]
        while stack:
            a=stack.pop()
            if a in group: continue
            group.add(a); stack.extend(strong[a]-group)
        seen.update(group)
        if len(group)<2: continue
        internal=sum(a in group and b in group for a,b in links)
        incoming=sum(a not in group and b in group for a,b in links)
        outgoing=sum(a in group and b not in group for a,b in links)
        rows=[hot.get(symbols[a],{}) for a in group]
        if not any(r.get('review_candidate') for r in rows): continue
        candidates.append(dict(entities=sorted(symbols[a] for a in group), internal_edges=internal,
            incoming_edges=incoming,outgoing_edges=outgoing,
            observed_edge_retention=internal/(internal+incoming+outgoing),
            changes=sum(r.get('changes',0) for r in rows),
            status='review_hypothesis', extraction_qualified=False))
    candidates.sort(key=lambda r:(-r['observed_edge_retention'],-r['changes'],r['entities']))
    return dict(snapshot_id=graph['snapshot_id'], matched_history_symbols=len(set(reverse)&set(hot)),
        graph_symbols=len(symbols), candidates=candidates, threshold=threshold,
        freshness_verified=False, execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph',type=Path,required=True); p.add_argument('--history',type=Path,required=True)
    p.add_argument('--threshold',type=float,default=.5)
    a=p.parse_args()
    print(json.dumps(partition(json.loads(a.graph.read_text()),json.loads(a.history.read_text()),a.threshold),indent=2))

if __name__=='__main__': main()
