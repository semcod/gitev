"""Detached Git worktree variants for trusted repositories; never publish changes."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path


def git(root, *args):
    env = {k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env['GIT_TERMINAL_PROMPT'] = '0'
    return subprocess.run(['git','-c','core.hooksPath=/dev/null','-C',str(root),*args], env=env, check=True, capture_output=True, text=True, timeout=120).stdout.strip()


def prepare(projects, out, variants=('baseline','candidate')):
    out = Path(out).resolve()
    variants = tuple(variants)
    if not projects or len(set(variants)) != len(variants) or not variants:
        raise ValueError('projects and unique variants required')
    if any(not re.fullmatch(r'[A-Za-z0-9_-]+',v) for v in variants):
        raise ValueError('invalid variant')
    roots = {}; revisions = {}
    for key, path in sorted(projects.items()):
        if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*',key):
            raise ValueError('invalid project ID')
        root = Path(path).resolve(strict=True)
        if Path(git(root,'rev-parse','--show-toplevel')).resolve() != root:
            raise ValueError('repository root required')
        if any(root.is_relative_to(p) or p.is_relative_to(root) for p in [out,*roots.values()]):
            raise ValueError('overlapping roots')
        if git(root,'status','--porcelain','--untracked-files=all'):
            raise ValueError('dirty repository: '+key)
        roots[key]=root; revisions[key]=git(root,'rev-parse','HEAD')
        if any(line.startswith(('120000 ','160000 ')) for line in git(root,'ls-tree','-r',revisions[key]).splitlines()):
            raise ValueError('symlinks and submodules unsupported')
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    manifest={'projects':{k:{'original':str(p),'commit':revisions[k]} for k,p in roots.items()},'variants':list(variants),'execution_authorized':False}
    created=[]
    try:
        for variant in variants:
            for key,root in roots.items():
                dest=out/variant/key; dest.parent.mkdir(parents=True,exist_ok=True)
                git(root,'worktree','add','--detach',str(dest),revisions[key]); created.append((root,dest))
        (out/'worktrees.json').write_text(json.dumps(manifest,indent=2))
    except BaseException:
        for root,dest in reversed(created):
            try: git(root,'worktree','remove',str(dest))
            except Exception: pass
        raise
    return manifest


def inspect(out):
    out=Path(out).resolve(); m=json.loads((out/'worktrees.json').read_text()); result={}
    for variant in m['variants']:
        result[variant]={}
        for key,entry in m['projects'].items():
            path=out/variant/key
            result[variant][key]={'head':git(path,'rev-parse','HEAD'),'baseline_commit':entry['commit'],'changes':git(path,'status','--porcelain','--untracked-files=all')}
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('prepare'); a.add_argument('--projects',required=True); a.add_argument('--out',required=True); a.add_argument('--variant',action='append')
    a=sub.add_parser('inspect'); a.add_argument('--out',required=True)
    a=p.parse_args(argv)
    result=prepare(json.loads(Path(a.projects).read_text()),a.out,a.variant or ('baseline','candidate')) if a.command=='prepare' else inspect(a.out)
    print(json.dumps(result,indent=2)); return 0

if __name__=='__main__': raise SystemExit(main())
