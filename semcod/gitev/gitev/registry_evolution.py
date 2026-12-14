"""Generate advisory recipe registry snapshots; never grant execution rights."""
import argparse
import hashlib
import json
import re
from pathlib import Path


from .fingerprints import digest_json_compact as digest


def generate(reports):
    entries = {}
    for report in reports:
        if report.get('status') != 'static_worktree_candidate':
            continue
        candidate = report['recipe']; recipe = candidate['recipe']
        if recipe['operation'] != 'refactor.rewrite_import' or set(recipe['arguments']) != {'old_module','new_module'}:
            raise ValueError('unsupported recipe')
        if any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z_]\w*(\.[A-Za-z_]\w*)*',v,re.ASCII) for v in recipe['arguments'].values()):
            raise ValueError('invalid module')
        cases = report['cases']
        if not cases or not all(c.get('passed') is True for c in cases) or not any(c['rewrites']==0 for c in cases) or not any(c['rewrites']>0 for c in cases):
            raise ValueError('incomplete static evidence')
        key = digest(recipe)
        row = entries.setdefault(key, {'uri':'urn:gitev:recipe:'+key,'recipe':recipe,'evidence':[], 'status':'static_candidate','execution_authorized':False,'registry_qualified':False})
        row['evidence'].append(digest(report))
    for row in entries.values(): row['evidence'] = sorted(set(row['evidence']))
    body={'schema':'gitev.recipe-registry-preview/v1','entries':[entries[k] for k in sorted(entries)],'execution_authorized':False}
    return dict(body, revision=digest(body))


def project(registry, revision):
    body={k:v for k,v in registry.items() if k!='revision'}
    if digest(body)!=registry['revision'] or revision!=registry['revision']:
        raise ValueError('stale or corrupt registry')
    rows=[{'id':i,'uri':r['uri']} for i,r in enumerate(registry['entries'][:4])]
    return {'revision':revision,'candidates':rows,'toon':f'candidates[{len(rows)}]{{id,uri}}:\n'+''.join(f"  {r['id']},{r['uri']}\n" for r in rows),'grammar':'root ::= '+' | '.join([json.dumps(str(r['id'])) for r in rows]+['"STOP"']),'execution_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--report',action='append',required=True); p.add_argument('--previous'); a=p.parse_args()
    registry=generate([json.loads(Path(x).read_text()) for x in a.report]); previous=json.loads(Path(a.previous).read_text()) if a.previous else None
    if previous: project(previous,previous['revision'])
    retired=sorted({r['uri'] for r in previous['entries']}-{r['uri'] for r in registry['entries']}) if previous else []
    print(json.dumps({'registry':registry,'projection':project(registry,registry['revision']),'retired':retired},indent=2))

if __name__=='__main__': main()
