"""Read-only cross-organization lookup over generated URIOps snapshots."""
import argparse
import json
from pathlib import Path
from uriops.epoch import validate_epoch
from uriops.discovery import digest


def lookup(snapshot, root, revision, scopes, query='', fingerprint=None, limit=4):
    if not 1 <= limit <= 4 or not scopes or not (query.strip() or fingerprint):
        raise ValueError('query, explicit scopes and limit 1..4 required')
    validate_epoch(snapshot, revision, root)
    allowed = set(scopes)
    rows = []
    caps = {c['symbol_id']: c for c in snapshot.get('capabilities', [])}
    for s in snapshot.get('symbols', []):
        scope = 'scope://github.com/' + s['project']
        if scope not in allowed or s['id'] not in caps:
            continue
        c = caps[s['id']]
        if fingerprint and fingerprint not in (s['ast'], s['body_fingerprint']):
            continue
        if query and query.casefold() not in s['symbol'].casefold():
            continue
        rows.append(dict(uri=c['urn'], project=s['project'], label=s['symbol'], kind='symbol', path=s['path'], score=int(s['symbol'].casefold()==query.casefold())))
    if not fingerprint:
        for r in snapshot.get('records', []):
            if r['scope'] in allowed and query.casefold() in r['label'].casefold():
                rows.append(dict(uri=r['uri'], project=r['scope'].split('github.com/',1)[1], label=r['label'], kind=r['kind'], path=r['manifest'], score=int(r['label'].casefold()==query.casefold())))
    rows.sort(key=lambda r:(-r['score'],r['uri']))
    selected = [dict(r, choice=str(i)) for i,r in enumerate(rows[:limit])]
    # JSON-quoted cells prevent labels from injecting rows into the projection.
    toon = 'candidates[%d]{choice,uri,kind,label}:\n' % len(selected)
    toon += '\n'.join('  '+','.join(json.dumps(r[k],ensure_ascii=True) for k in ('choice','uri','kind','label')) for r in selected)
    grammar = 'root ::= ' + ' | '.join(json.dumps(x) for x in [r['choice'] for r in selected]+['MORE_EVIDENCE','STOP'])
    body = dict(schema='gitev.reuse-menu.v1',revision=revision,scopes=sorted(allowed),query=query,fingerprint=fingerprint,total=len(rows),limit=limit,candidates=selected,toon=toon,gbnf=grammar,execution_authorized=False,publication_authorized=False)
    validate_epoch(snapshot, revision, root)
    return dict(body, menu_sha256=digest(body))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',required=True); p.add_argument('--registry',required=True); p.add_argument('--revision',required=True)
    p.add_argument('--scope',action='append',required=True); p.add_argument('--query',default=''); p.add_argument('--fingerprint'); p.add_argument('--limit',type=int,default=4)
    a=p.parse_args()
    print(json.dumps(lookup(json.loads(Path(a.registry).read_text()),a.root,a.revision,a.scope,a.query,a.fingerprint,a.limit),indent=2))

if __name__=='__main__': main()
