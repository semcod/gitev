"""Compare architecture snapshots using stable symbol identities."""
import argparse
import json
from pathlib import Path


def normalize(graph, aliases=None):
    if graph.get('schema') != 'grapholog.graph.v1':
        raise ValueError('unsupported graph schema')
    nodes = {n['id']: n for n in graph['nodes']}
    if len(nodes) != len(graph['nodes']):
        raise ValueError('duplicate node id')
    symbols = {}
    owners = {}
    for key, n in nodes.items():
        if n['kind'] != 'symbol':
            continue
        owner = nodes[n['project_id']]['label']
        identity = owner + '/' + n['path'] + '::' + n['symbol']['qualname']
        identity = (aliases or {}).get(identity, identity)
        if identity in owners:
            raise ValueError('ambiguous symbol identity')
        symbols[key] = identity
        owners[identity] = owner
    edges = set()
    for e in graph['edges']:
        a, b = e['source'], e['target']
        if a not in nodes or b not in nodes:
            raise ValueError('dangling edge')
        if a in symbols and b in symbols and a != b and e['kind'] in ('calls', 'imports'):
            edges.add((symbols[a], symbols[b], e['kind']))
    return owners, edges


def _strongly_connected_components(nodes, adj):
    """Compute strongly connected components using iterative Tarjan's algorithm."""
    index = 0
    indices = {}
    lowlink = {}
    stack = []
    on_stack = set()
    components = []

    for root in sorted(nodes):
        if root in indices:
            continue
        call_stack = [(root, iter(sorted(adj.get(root, ()))))]
        indices[root] = lowlink[root] = index
        index += 1
        stack.append(root)
        on_stack.add(root)

        while call_stack:
            v, neighbors = call_stack[-1]
            try:
                w = next(neighbors)
                if w not in indices:
                    indices[w] = lowlink[w] = index
                    index += 1
                    stack.append(w)
                    on_stack.add(w)
                    call_stack.append((w, iter(sorted(adj.get(w, ())))))
                elif w in on_stack:
                    if indices[w] < lowlink[v]:
                        lowlink[v] = indices[w]
            except StopIteration:
                call_stack.pop()
                if lowlink[v] == indices[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on_stack.remove(w)
                        comp.append(w)
                        if w == v:
                            break
                    components.append(comp)
                if call_stack:
                    parent = call_stack[-1][0]
                    if lowlink[v] < lowlink[parent]:
                        lowlink[parent] = lowlink[v]
    return components


def metrics(state):
    owners, edges = state
    cross = sum(owners[a] != owners[b] for a, b, _ in edges)
    repo_nodes = set(owners.values())
    adj = {repo: set() for repo in repo_nodes}
    for a, b, _ in edges:
        if owners[a] != owners[b]:
            adj[owners[a]].add(owners[b])
    cycles = sorted(sorted(g) for g in _strongly_connected_components(repo_nodes, adj) if len(g) > 1)
    return dict(symbols=len(owners), repositories=len(repo_nodes), edges=len(edges), cross_edges=cross, cross_ratio=cross/len(edges) if edges else None, cyclic_repository_groups=cycles)


def distance(state, expected):
    owners, edges = state
    target, target_edges = expected
    mismatches = sum(owners.get(s) != target.get(s) for s in owners.keys() | target.keys())
    return dict(placement_mismatches=mismatches, edge_mismatches=len(edges ^ target_edges))


def compare(baseline, candidate, expected, aliases=None):
    aliases = aliases or {}
    states = [normalize(g, aliases.get(k)) for k,g in zip(('baseline','candidate','expected'), (baseline,candidate,expected))]
    before, after, target = states
    b, c = distance(before,target), distance(after,target)
    delta = {k:b[k]-c[k] for k in b}
    direction = 'improved' if all(v>=0 for v in delta.values()) and any(v>0 for v in delta.values()) else 'regressed' if all(v<=0 for v in delta.values()) and any(v<0 for v in delta.values()) else 'unchanged' if not any(delta.values()) else 'mixed'
    return dict(metrics={k:metrics(s) for k,s in zip(('baseline','candidate','expected'),states)}, distance_before=b,distance_after=c, improvement=delta,direction=direction, missing_symbols=sorted(before[0].keys()-after[0].keys()), added_symbols=sorted(after[0].keys()-before[0].keys()), behavioral_verified=False, freshness_verified=False, execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','candidate','expected','aliases'):
        p.add_argument('--'+name,type=Path,required=name!='aliases')
    a=p.parse_args()
    print(json.dumps(compare(*(json.loads(getattr(a,k).read_text()) for k in ('baseline','candidate','expected')), aliases=json.loads(a.aliases.read_text()) if a.aliases else None),indent=2))

if __name__=='__main__': main()
