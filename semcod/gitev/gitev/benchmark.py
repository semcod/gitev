"""Read-only organization history benchmark; no execution authority."""
import argparse
import collections
import json
from pathlib import Path
import subprocess
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from . import scan, git, analyze


def benchmark(root, org, days=90, all_refs=False, cache=None, workers=1):
    if days < 1:
        raise ValueError('days must be positive')
    base = Path(root).resolve() / org
    events, inventory, errors = [], [], []
    repos = [repo for repo in sorted(base.iterdir())
             if not repo.is_symlink() and (repo / '.git').exists()]
    if type(workers) is not int or not 1 <= workers <= 32:
        raise ValueError('workers must be between 1 and 32')
    def collect(repo):
        name = f'{org}/{repo.name}'
        try:
            shallow = git(repo, 'rev-parse', '--is-shallow-repository').strip() == 'true'
            if cache is not None:
                from .history_cache import cached_scan
                rows, stats = cached_scan(repo, cache, all_refs)
            else:
                rows, stats = list(scan(repo, all_refs=all_refs)), {}
            for row in rows:
                row['repo'] = repo.name
            return rows, {'project': name, 'commits': len(rows), 'shallow': shallow, 'cache': stats}, None
        except (OSError, subprocess.CalledProcessError, ValueError, sqlite3.Error) as exc:
            return [], None, {'project': name, 'error': str(exc)}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for rows, item, error in pool.map(collect, repos):
            events.extend(rows)
            if item is not None: inventory.append(item)
            if error is not None: errors.append(error)
    result = analyze(sorted(events, key=lambda e: (e['time'], e['sha'])))
    anchor = max((e['time'] for e in events), default=0)
    width = days * 86400
    recent, previous = collections.Counter(), collections.Counter()
    for e in events:
        age = anchor - e['time']
        bucket = recent if age < width else previous if age < 2*width else None
        if bucket is not None:
            bucket.update(e['repo']+'/'+x for x in e['entities'])
    for row in result['hotspots']:
        key = row['entity']; a, b = previous[key], recent[key]
        row.update(entity=org+'/'+key, previous_changes=a, recent_changes=b,
                   acceleration_ratio=b/a if a else None,
                   review_candidate=bool(row['hotspot'] and a and b>a),
                   extraction_qualified=False)
    for edge in result['coupling']:
        for k in ('a','b'): edge[k] = org+'/'+edge[k]
    for group in result['candidates']:
        group['entities'] = [org+'/'+x for x in group['entities']]
    result['repositories'] = {org+'/'+k:v for k,v in result['repositories'].items()}
    result.update(inventory=inventory, errors=errors, window_days=days, anchor_epoch=anchor or None,
                  local_history_nonshallow=bool(inventory) and not errors and not any(x['shallow'] for x in inventory),
                  history_scope='all_refs' if all_refs else 'HEAD', merges_excluded=True,
                  execution_authorized=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True); p.add_argument('--org',required=True)
    p.add_argument('--days',type=int,default=90); p.add_argument('--all-refs',action='store_true')
    p.add_argument("--cache", type=Path)
    p.add_argument("--workers", type=int, default=1, choices=range(1,33), metavar="1..32")
    a=p.parse_args()
    if not a.org or Path(a.org).name != a.org or a.org in ('.','..'):
        p.error('invalid organization')
    result=benchmark(a.root,a.org,a.days,a.all_refs,a.cache,a.workers)
    print(json.dumps(result,indent=2))
    return 0 if result['local_history_nonshallow'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
