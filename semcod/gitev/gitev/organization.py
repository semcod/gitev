"""Read-only organization evolution from integrity-checked registry publications."""
import json
from pathlib import Path
from collections import Counter


def load(path):
    from uriops.discovery import digest
    data = json.loads(Path(path).read_text())
    revision = data['revision']
    if digest({k:v for k,v in data.items() if k != 'revision'}) != revision:
        raise ValueError('registry integrity mismatch')
    counts = Counter(s['project'] for s in data.get('symbols', []))
    projects = {}
    for row in data['inventory']:
        name = row['project']
        if name in projects:
            raise ValueError('duplicate project')
        projects[name] = {'files':row['files'], 'symbols':counts[name], 'tree_digest':row['tree_digest']}
    edges = sorted({tuple(e) for e in data.get('dependency_graph', {}).get('edges', [])})
    return {'revision':revision, 'projects':projects, 'edges':edges,
            'symbol_errors':len(data.get('symbol_errors', [])), 'execution_authorized':False}


def compare(baseline, current, target=None):
    old, new = baseline['projects'], current['projects']
    expected = set(target['projects']) if target is not None else None
    rows = []
    for name in sorted(old.keys() | new.keys() | (expected or set())):
        a,b = old.get(name),new.get(name)
        mark = '+' if a is None and b is not None else '-' if a is not None and b is None else '~' if a != b else ' '
        rows.append({'project':name,'mark':mark,'baseline':a,'current':b,
                     'target':None if expected is None else name in expected})
    before, after = set(map(tuple,baseline['edges'])),set(map(tuple,current['edges']))
    return {'rows':rows,'edges_added':sorted(after-before),'edges_removed':sorted(before-after),
            'baseline_revision':baseline['revision'],'current_revision':current['revision'],
            'symbol_errors':current['symbol_errors'],'workspace_freshness':'not_verified',
            'execution_authorized':False}


def lines(view):
    yield 'BASELINE '+view['baseline_revision'][:12]+' | CURRENT '+view['current_revision'][:12]
    yield 'Published registry; live workspace freshness not verified'
    yield 'Project | baseline files/symbols -> current files/symbols | target'
    for r in view['rows']:
        def count(x): return '-' if x is None else f"{x['files']}/{x['symbols']}"
        target = '?' if r['target'] is None else 'yes' if r['target'] else 'no'
        yield f"{r['mark']} {r['project']} | {count(r['baseline'])} -> {count(r['current'])} | {target}"
    for mark,key in [('+','edges_added'),('-','edges_removed')]:
        for a,b in view[key]: yield f'{mark} dependency {a} -> {b}'
    yield f"Symbol parse errors: {view['symbol_errors']} | no migration verification"
