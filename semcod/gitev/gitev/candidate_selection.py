"""Rank experimental candidates; never authorize execution or publication."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from .parallel_strategy import STRATEGIES
from .worktrees import inspect


def select(report):
    if report.get('validation') != 'exact_bytes_and_syntax_only':
        raise ValueError('unsupported validation contract')
    rows = report['rows']
    if sorted(r['strategy'] for r in rows) != sorted(STRATEGIES):
        raise ValueError('missing or duplicate strategies')
    baseline = report['worktrees']['baseline']
    if not baseline or any(v['changes'] or v['head'] != v['baseline_commit'] for v in baseline.values()):
        raise ValueError('invalid baseline')
    eligible, excluded = [], []
    for r in rows:
        name = r['strategy']
        states = report['worktrees'][name]
        if set(states) != set(baseline) or any(v['head'] != baseline[k]['head'] or v['baseline_commit'] != baseline[k]['head'] for k,v in states.items()):
            raise ValueError('inconsistent revisions')
        if r['status'] != 'pass':
            excluded.append({'strategy':name,'reason':r['status']}); continue
        calls, tokens, seconds = r['calls'], r['tokens'], r['seconds']
        if type(calls) is not int or calls < 0 or (tokens is not None and (type(tokens) is not int or tokens < 0)) or type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds < 0:
            raise ValueError('invalid metrics')
        if tokens is None:
            excluded.append({'strategy':name,'reason':'missing_token_metrics'}); continue
        eligible.append(dict(strategy=name,calls=calls,tokens=tokens,seconds=seconds))
    eligible.sort(key=lambda r:(r['calls'],r['tokens'],r['seconds'],r['strategy']))
    return dict(status='experimental_candidate' if eligible else 'no_candidate', winner=eligible[0]['strategy'] if eligible else None, ranking=eligible,excluded=excluded, ranking_policy=['calls','tokens','seconds','strategy'], behavioral_verified=False, execution_authorized=False,publication_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',required=True); a=p.parse_args()
    root=Path(a.out); raw=(root/'strategy-report.json').read_bytes(); report=json.loads(raw)
    if inspect(root)!=report['worktrees']: raise ValueError('worktree status changed')
    result=select(report); result['report_sha256']=hashlib.sha256(raw).hexdigest()
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
