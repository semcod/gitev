"""Static discovery only: never imports or executes discovered code."""
import argparse
import hashlib
import json
import os
import re
import tomllib
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def scan(root, only=None):
    root = Path(root).resolve()
    records, errors = [], []
    from .epoch import projects
    for org, repo in projects(root):
        if only is not None and f'{org.name}/{repo.name}' not in only:
            continue
        for folder, dirs, files in os.walk(repo, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in {'node_modules','vendor','build','dist','__pycache__'} and not (Path(folder)/d).is_symlink())
            for name in sorted(files):
                p = Path(folder)/name
                if p.is_symlink() or name not in {'pyproject.toml','package.json','openapi.json','Dockerfile','compose.yml','compose.yaml','docker-compose.yml','docker-compose.yaml'}:
                    continue
                rel = p.relative_to(repo).as_posix()
                try:
                    if p.stat().st_size > 2_000_000: raise ValueError('manifest too large')
                    raw = p.read_bytes()
                    entries = []
                    if name == 'pyproject.toml':
                        data = tomllib.loads(raw.decode())
                        entries = [('cli', k) for k,v in data.get('project',{}).get('scripts',{}).items() if isinstance(v,str)]
                    elif name == 'package.json':
                        data = json.loads(raw)
                        entries = [('node-script', k) for k in data.get('scripts',{})]
                    elif name == 'openapi.json':
                        data = json.loads(raw)
                        entries = [('rest', method.upper()+' '+path) for path, spec in data.get('paths',{}).items() if isinstance(spec,dict) for method in spec if method in {'get','post','put','patch','delete','head','options','trace'}]
                    else:
                        entries = [('environment',name)]
                    for kind, key in sorted(entries):
                        identity = digest([rel,kind,key])[:24]
                        records.append({'uri':f'proc://{org.name}/{repo.name}/{kind}/{identity}/v1','scope':f'scope://github.com/{org.name}/{repo.name}','kind':kind,'label':key,'manifest':rel,'source_sha256':hashlib.sha256(raw).hexdigest(),'status':'discovered','identity_status':'unverified','execution_allowed':False})
                except (ValueError,TypeError,AttributeError,OSError) as exc:
                    errors.append({'project':f'{org.name}/{repo.name}','manifest':rel,'error':type(exc).__name__})
    return {'schema':'uriops.discovery-preview/v1','records':sorted(records,key=lambda r:r['uri']),'errors':errors}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',required=True); p.add_argument('--out',required=True); a=p.parse_args()
    result=scan(a.root); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    groups={}
    for row in result['records']:
        org,repo=row['scope'].split('/')[-2:]; groups.setdefault((org,repo),[]).append(row)
    for (org,repo), rows in groups.items():
        dest=out/org/repo; dest.mkdir(parents=True,exist_ok=True)
        (dest/'discovery-preview.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
    (out/'discovery-preview.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'records':len(result['records']),'errors':len(result['errors']),'sha256':digest(result)}))

if __name__=='__main__': main()
