"""Portable read-only analysis jobs; transport-neutral JSON contracts."""
import argparse
import hashlib
import json
from pathlib import Path
from . import git, scan


from .fingerprints import digest_json_compact as digest


def repository(root, project):
    parts = project.split('/')
    if len(parts) != 2 or any(not p or p in ('.', '..') or '\\' in p for p in parts):
        raise ValueError('invalid project')
    root = Path(root).resolve()
    path = root.joinpath(*parts)
    if path.resolve() != path or not (path / '.git').exists():
        raise ValueError('invalid repository')
    return path


def plan(root, org):
    if not org or Path(org).name != org or org in ('.', '..'):
        raise ValueError('invalid organization')
    jobs = []
    for path in sorted((Path(root)/org).iterdir()):
        if not (path/'.git').exists() or path.is_symlink():
            continue
        project = org+'/'+path.name
        repo = repository(root, project)
        body = dict(project=project, commit=git(repo,'rev-parse','HEAD').strip(), operation='proc://gitev/history/analyze/v1')
        jobs.append(dict(body, job_id=digest(body)))
    return jobs


def execute(root, job):
    body = {k:job[k] for k in ('project','commit','operation')}
    if job['job_id'] != digest(body) or body['operation'] != 'proc://gitev/history/analyze/v1':
        raise ValueError('invalid job')
    repo = repository(root, body['project'])
    def check():
        if git(repo,'rev-parse','HEAD').strip() != body['commit']:
            raise ValueError('revision mismatch')
        if git(repo,'rev-parse','--is-shallow-repository').strip() != 'false':
            raise ValueError('shallow history')
    check()
    rows = list(scan(repo, all_refs=False))
    check()
    result = dict(job_id=job['job_id'], project=body['project'], commit=body['commit'], rows=rows)
    return dict(result, sha256=digest(result))


def aggregate(jobs, receipts):
    expected = {j['job_id']:j for j in jobs}
    if len(expected)!=len(jobs): raise ValueError('duplicate jobs')
    found = {}
    for r in receipts:
        body = {k:v for k,v in r.items() if k!='sha256'}
        j = expected.get(r['job_id'])
        if not j or r['sha256']!=digest(body) or any(r[k]!=j[k] for k in ('project','commit')):
            raise ValueError('invalid receipt')
        if r['job_id'] in found and found[r['job_id']]!=r: raise ValueError('conflicting receipt')
        found[r['job_id']]=r
    missing = sorted(expected.keys()-found.keys())
    return dict(status='incomplete' if missing else 'collected', missing=missing, receipts=[found[k] for k in sorted(found)], authenticated=False, execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('plan'); a.add_argument('--root',required=True); a.add_argument('--org',required=True)
    a=s.add_parser('worker'); a.add_argument('--root',required=True); a.add_argument('--job',required=True)
    a=s.add_parser('collect'); a.add_argument('--jobs',required=True); a.add_argument('--receipts',required=True)
    a=p.parse_args()
    def read(path): return json.loads(Path(path).read_text())
    result=plan(a.root,a.org) if a.cmd=='plan' else execute(a.root,read(a.job)) if a.cmd=='worker' else aggregate(read(a.jobs),read(a.receipts))
    print(json.dumps(result,indent=2))
    return int(isinstance(result,dict) and result.get('status')=='incomplete')

if __name__=='__main__': raise SystemExit(main())
