"""Compare partition thresholds on identical graph and history evidence."""
import argparse
import json
import time
from pathlib import Path
from .partition import partition


def benchmark(graph, history, thresholds=(.3,.5,.7,.9)):
    rows=[]
    for threshold in sorted(set(thresholds)):
        start=time.perf_counter()
        report=partition(graph,history,threshold)
        groups=report['candidates']
        internal=sum(g['internal_edges'] for g in groups)
        boundary=sum(g['incoming_edges']+g['outgoing_edges'] for g in groups)
        covered=len({e for g in groups for e in g['entities']})
        rows.append(dict(threshold=threshold, components=len(groups), covered_symbols=covered,
                         coverage=covered/report['graph_symbols'] if report['graph_symbols'] else None,
                         retention=internal/(internal+boundary) if internal+boundary else None,
                         seconds=time.perf_counter()-start, candidates=groups))
    # Pareto comparison: maximize coverage and retention, excluding empty results.
    valid=[r for r in rows if r['retention'] is not None]
    frontier=[r['threshold'] for r in valid if not any(
        s['coverage']>=r['coverage'] and s['retention']>=r['retention'] and
        (s['coverage']>r['coverage'] or s['retention']>r['retention']) for s in valid)]
    return dict(snapshot_id=graph['snapshot_id'], variants=rows, pareto_thresholds=frontier,
                execution_authorized=False, architecture_verified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph',type=Path,required=True)
    p.add_argument('--history',type=Path,required=True)
    p.add_argument('--threshold',type=float,action='append')
    a=p.parse_args()
    print(json.dumps(benchmark(json.loads(a.graph.read_text()),json.loads(a.history.read_text()),a.threshold or (.3,.5,.7,.9)),indent=2))

if __name__=='__main__': main()
