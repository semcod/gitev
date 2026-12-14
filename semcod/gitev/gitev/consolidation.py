"""Generate review-only consolidation proposals from verified structural matches."""
import argparse
import json
import re
import shlex
from pathlib import Path
from .mesh_analysis import repository, digest
from .duplication import run_git
from .semantic_duplication import fingerprints


def propose(root, report, fingerprint, canonical, revision, baselines):
    if report.get('schema') != 'gitev.structural_similarity.v1' or not re.fullmatch('[a-f0-9]{64}', revision):
        raise ValueError('invalid report or revision')
    matches = [g for g in report['candidates'] if g['sha256'] == fingerprint]
    if len(matches) != 1:
        raise ValueError('ambiguous group')
    rows = matches[0]['occurrences']
    if canonical not in rows or len({r['project'] for r in rows}) < 2:
        raise ValueError('invalid canonical occurrence')
    seen = set()
    for r in rows:
        project, path, symbol = (r[k] for k in ('project','path','symbol'))
        if len(project.split('/')) != 2 or not all(re.fullmatch('[A-Za-z0-9_.-]+', p) and p not in ('.','..') for p in (project+'/'+path).split('/')) or not path.endswith('.py') or not symbol.isidentifier():
            raise ValueError('invalid occurrence')
        key = (project,path,symbol)
        if key in seen: raise ValueError('duplicate occurrence')
        seen.add(key)
        repo = repository(root, project)
        if run_git(repo,'rev-parse','HEAD').decode().strip() != r['commit']:
            raise ValueError('stale commit')
        raw = run_git(repo,'show',r['commit']+':'+path)
        found = [(n,l,f) for n,l,f in fingerprints(raw) if n == symbol]
        if found != [(symbol,r['line'],fingerprint)]:
            raise ValueError('fingerprint mismatch or ambiguous symbol')
    projects = sorted({r['project'] for r in rows})
    if set(baselines) != set(projects) or any(not re.fullmatch('urn:sha256:[a-f0-9]{64}',v) for v in baselines.values()):
        raise ValueError('baseline references required')
    lines = ['REFACTOR ConsolidationEvidence','VERSION 2','SCOPE scope://github.com/'+canonical['project'],'REGISTRY '+revision]
    def step(op,args):
        n = len(lines)-3
        lines.append(f'STEP s{n} {op} WITH '+shlex.quote(json.dumps(args,sort_keys=True))+(f' AFTER s{n-1}' if n>1 else ''))
    for p in projects:
        for op in ('observe.scan','observe.baseline','observe.dependency_graph'):
            step(op,{'project':p})
        step('test.differential',{'project':p,'baseline_ref':baselines[p]})
    result = dict(schema='gitev.consolidation.v1',status='review_only',canonical=canonical,alternatives=[r for r in rows if r!=canonical],registry_revision=revision,required_scopes=['scope://github.com/'+p for p in projects],evidence_dsl='\n'.join(lines+['END','']),blockers=['verify_registry_epoch','verify_package_and_license','verify_contracts_and_behavior','discover_consumers','define_typed_consolidation_operation','policy_authority'],execution_authorized=False,publication_authorized=False)
    return dict(result,sha256=digest(result))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--spec',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(propose(a.root,json.loads(a.report.read_text()),**json.loads(a.spec.read_text())),indent=2))

if __name__=='__main__': main()
