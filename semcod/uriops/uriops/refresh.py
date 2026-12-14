"""Atomic discovery snapshots; never grant execution authority."""
import argparse
import fcntl
from .epoch import inventory
import json
import os
import tempfile
from pathlib import Path
from .discovery import scan, digest
from .lineage import collect, compare
from .capability import project
from .impact import graph, affected
from .import_graph import graph as import_graph


def refresh(root, out):
    out = Path(out).resolve()
    root = Path(root).resolve()
    if out == root or out.is_relative_to(root):
        raise ValueError('registry output must be outside scanned workspace')
    out.mkdir(parents=True, exist_ok=True)
    with (out / ".refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _refresh(root, out)

def _refresh(root, out):
    before = inventory(root)
    current = out / 'current.json'
    previous = json.loads(current.read_text()) if current.exists() else {'records': []}
    # Cache only trusted-by-local-filesystem, internally consistent snapshots.
    compiler = digest([Path(__file__).read_text(), Path(__file__).with_name('discovery.py').read_text(), Path(__file__).with_name('epoch.py').read_text(), Path(__file__).with_name('lineage.py').read_text(), Path(__file__).with_name('capability.py').read_text(), Path(__file__).with_name('impact.py').read_text(), Path(__file__).with_name('import_graph.py').read_text(), Path(__file__).with_name('semantic.py').read_text()])
    valid = previous.get('revision') == digest({k:v for k,v in previous.items() if k != 'revision'}) and previous.get('compiler') == compiler
    prior = {r['project']:r for r in previous.get('inventory', [])} if valid else {}
    unchanged = {r['project'] for r in before if prior.get(r['project']) == r}
    changed = {r['project'] for r in before} - unchanged
    result = scan(root, only=changed)
    result['records'] += [r for r in previous['records'] if r['scope'].split('github.com/',1)[-1] in unchanged]
    result['records'].sort(key=lambda r:r['uri'])
    symbols, symbol_errors = collect(root, only=changed)
    symbols += [r for r in previous.get('symbols', []) if r['project'] in unchanged]
    symbol_errors += [r for r in previous.get('symbol_errors', []) if r['project'] in unchanged]
    result['symbols'] = sorted(symbols, key=lambda r:r['id'])
    result['symbol_errors'] = sorted(symbol_errors, key=lambda r:(r['project'],r['path']))
    result['dependency_graph'] = graph(root)
    result['import_graph'] = import_graph(root)
    for field in ('edges', 'unknown', 'ambiguous'):
        a = result['dependency_graph'][field] + result['import_graph'][field]
        result['dependency_graph'][field] = [list(x) for x in sorted(set(map(tuple,a)))] if field == 'edges' else sorted(set(a))
    after = inventory(root)
    if before != after:
        raise RuntimeError('workspace changed during discovery')
    result['inventory'] = after
    result['compiler'] = compiler
    if result['errors']:
        raise RuntimeError('discovery failed; previous snapshot is not valid for this CI run')
    old = {r['uri']: r for r in previous['records']}
    new = {r['uri']: r for r in result['records']}
    delta = {'added': sorted(new.keys()-old.keys()), 'removed': sorted(old.keys()-new.keys()), 'changed': sorted(k for k in old.keys() & new.keys() if old[k]!=new[k])}
    lineage = compare(previous.get('symbols', []), result['symbols']) if valid and not symbol_errors and not previous.get('symbol_errors') else {'moves': [], 'split_candidates': [], 'structural_candidates': []}
    result['capabilities'] = project(result['symbols'], previous if valid else None, lineage['moves'])
    revision = digest(result)
    snapshot = dict(result, revision=revision)
    old_projects = {r['project'] for r in previous.get('inventory', [])}
    new_projects = {r['project'] for r in after}
    delta['projects_added'] = sorted(new_projects-old_projects)
    delta['projects_removed'] = sorted(old_projects-new_projects)
    impact = affected(previous.get('dependency_graph', {}), result['dependency_graph'], changed | (old_projects-new_projects))
    fd, tmp = tempfile.mkstemp(dir=out, prefix='.snapshot-')
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(snapshot, f, sort_keys=True); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, current)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return {'revision': revision, 'delta': delta, 'records': len(new), 'lineage': lineage, 'impact': impact, 'symbol_errors': len(symbol_errors), 'rescanned': sorted(changed), 'reused': sorted(unchanged)}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',required=True); p.add_argument('--out',required=True); a=p.parse_args()
    print(json.dumps(refresh(a.root,a.out),sort_keys=True))

if __name__=='__main__': main()
