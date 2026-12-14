"""Compare graph partition algorithms on the same historically weighted edges."""
import argparse
import json
from pathlib import Path
from .partition import partition


def compare(graph, history, threshold=.5):
    import networkx as nx
    reference = partition(graph, history, threshold)
    nodes = {n['id']: n for n in graph['nodes']}
    symbols = {k: nodes[n['project_id']]['label']+'/'+n['path']+'::'+n['symbol']['qualname'] for k,n in nodes.items() if n['kind']=='symbol'}
    hot = {r['entity']:r for r in history['hotspots']}
    links = {(e['source'],e['target']) for e in graph['edges'] if e['kind'] in ('calls','imports') and e['source']!=e['target']}
    directed = nx.DiGraph()
    for a,b in sorted(links):
        if a not in symbols or b not in symbols or nodes[a]['project_id']!=nodes[b]['project_id']: continue
        x=set(hot.get(symbols[a],{}).get('commits',[])); y=set(hot.get(symbols[b],{}).get('commits',[]))
        if x and y and len(x&y)/len(x|y)>=threshold:
            directed.add_edge(a,b,weight=len(x&y)/len(x|y))
    undirected=directed.to_undirected()
    methods={'connected':nx.connected_components(undirected),'scc':nx.strongly_connected_components(directed)}
    if undirected.number_of_edges():
        methods.update(louvain=nx.community.louvain_communities(undirected,seed=0),greedy=nx.community.greedy_modularity_communities(undirected))
    else:
        methods.update(louvain=[],greedy=[])
    rows=[]
    for name,groups in methods.items():
        candidates=[]
        for g in groups:
            if len(g)<2 or not any(hot.get(symbols[a],{}).get('review_candidate') for a in g): continue
            i=sum(a in g and b in g for a,b in links); incoming=sum(a not in g and b in g for a,b in links); outgoing=sum(a in g and b not in g for a,b in links)
            candidates.append(dict(entities=sorted(symbols[a] for a in g),internal_edges=i,incoming_edges=incoming,outgoing_edges=outgoing,observed_edge_retention=i/(i+incoming+outgoing),status='review_hypothesis',extraction_qualified=False))
        candidates.sort(key=lambda c:c['entities'])
        covered=sum(len(c['entities']) for c in candidates); internal=sum(c['internal_edges'] for c in candidates); boundary=sum(c['incoming_edges']+c['outgoing_edges'] for c in candidates)
        rows.append(dict(algorithm=name,candidates=candidates,coverage=covered/len(symbols) if symbols else None,retention=internal/(internal+boundary) if internal+boundary else None))
    valid=[r for r in rows if r['retention'] is not None]
    frontier=[r['algorithm'] for r in valid if not any(s['coverage']>=r['coverage'] and s['retention']>=r['retention'] and (s['coverage']>r['coverage'] or s['retention']>r['retention']) for s in valid)]
    return dict(snapshot_id=reference['snapshot_id'],threshold=threshold,variants=rows,pareto=frontier,freshness_verified=False,execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph',type=Path,required=True); p.add_argument('--history',type=Path,required=True); p.add_argument('--threshold',type=float,default=.5)
    a=p.parse_args(); print(json.dumps(compare(json.loads(a.graph.read_text()),json.loads(a.history.read_text()),a.threshold),indent=2))

if __name__=='__main__': main()
