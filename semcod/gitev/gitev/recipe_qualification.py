"""Qualify import recipes on fresh detached worktrees; never authorize execution."""
import argparse
import hashlib
import json
from pathlib import Path
from .recipe_learning import mine
from .repair_loop import rewrite
from .worktrees import prepare, git


def qualify(projects, out, examples, cases):
    candidates = mine(examples)
    eligible = [c for c in candidates if c['status'] == 'replay_candidate']
    if len(eligible) != 1:
        raise ValueError('exactly one replay candidate required')
    recipe = eligible[0]
    if not cases or not any(c.get('negative') is True for c in cases) or not any(c.get('negative') is False for c in cases):
        raise ValueError('positive and negative cases required')
    out = Path(out).resolve()
    manifest = prepare(projects, out, ('baseline','candidate'))
    results = []
    seen = set()
    for case in cases:
        if set(case) != {'project','file','expected_sha256','negative'} or type(case['negative']) is not bool:
            raise ValueError('invalid case')
        key, rel = case['project'], Path(case['file'])
        if key not in projects or rel.is_absolute() or '..' in rel.parts or rel.suffix != '.py' or (key,rel) in seen:
            raise ValueError('invalid or duplicate case path')
        seen.add((key,rel))
        base = out/'baseline'/key/rel
        dest = out/'candidate'/key/rel
        if not base.is_file() or base.is_symlink() or dest.resolve()!=dest or dest.stat().st_nlink!=1:
            raise ValueError('unsafe case file')
        original = base.read_bytes()
        if dest.read_bytes()!=original:
            raise ValueError('candidate drift')
        updated,count = rewrite(original.decode('utf-8'), **{'old':recipe['recipe']['arguments']['old_module'],'new':recipe['recipe']['arguments']['new_module']})
        digest = hashlib.sha256(updated.encode()).hexdigest()
        passed = digest == case['expected_sha256'] and (count == 0 if case['negative'] else count > 0)
        if passed and count:
            dest.write_bytes(updated.encode())
        results.append({'project':key,'file':str(rel),'rewrites':count,'passed':passed,'actual_sha256':digest})
    for key, entry in manifest['projects'].items():
        if git(out/'baseline'/key,'status','--porcelain','--untracked-files=all') or git(out/'baseline'/key,'rev-parse','HEAD') != entry['commit']:
            raise RuntimeError('baseline drift')
    report={'recipe':recipe,'cases':results,'status':'static_worktree_candidate' if all(r['passed'] for r in results) else 'rejected','dynamic_verified':False,'policy_verified':False,'registry_qualified':False,'execution_authorized':False,'publication_authorized':False}
    (out/'qualification.json').write_text(json.dumps(report,indent=2))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('projects','out','examples','cases'): p.add_argument('--'+arg,required=True)
    a=p.parse_args(); load=lambda p:json.loads(Path(p).read_text())
    report=qualify(load(a.projects),a.out,load(a.examples),load(a.cases))
    print(json.dumps(report,indent=2)); return 0 if report['status']=='static_worktree_candidate' else 1

if __name__=='__main__': raise SystemExit(main())
