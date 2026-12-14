"""Local multi-repository candidate transaction; no publication or host code execution."""
import argparse
import json
import re
import shutil
from pathlib import Path
from .four_state import inventory, EXCLUDED
from .live import Events
from . import sensors


def prepare(projects, out):
    if not isinstance(projects, dict) or len(projects) < 2:
        raise ValueError('at least two projects required')
    roots = {}
    out = Path(out).resolve()
    for key, path in projects.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+', key) or key.split('/')[1] in ('.','..'):
            raise ValueError('invalid project ID')
        p = Path(path).resolve(strict=True)
        if not p.is_dir() or any(p.is_relative_to(q) or q.is_relative_to(p) for q in [out,*roots.values()]):
            raise ValueError('overlapping or invalid project roots')
        roots[key] = p
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    events = Events(out/'events.jsonl','refactor-001')
    manifest = {}
    for key,p in sorted(roots.items()):
        files = inventory(p)
        b,c = out/'baseline'/key,out/'candidate'/key
        shutil.copytree(p,b,symlinks=True,ignore=shutil.ignore_patterns(*EXCLUDED))
        shutil.copytree(b,c,symlinks=True)
        if any(inventory(x)!=files for x in (p,b,c)):
            raise RuntimeError('copy drift')
        manifest[key] = {'original':str(p),'files':files}
        events.emit('architecture',f'{key}: {len(files)} files copied',kind='SNAPSHOT_CREATED')
    (out/'multi-manifest.json').write_text(json.dumps(manifest,indent=2))
    return manifest


def compare(out,image,runner=None):
    out=Path(out).resolve(); manifest=json.loads((out/'multi-manifest.json').read_text())
    events=Events(out/'events.jsonl','refactor-001'); report={}
    for key,entry in manifest.items():
        b,c=out/'baseline'/key,out/'candidate'/key
        if inventory(b)!=entry['files']: raise RuntimeError('baseline drift')
        initial=inventory(c)
        kw={} if runner is None else {'runner':runner}
        def emit(e): events.emit('logs',f"{key} {e['phase']} {e['sensor']} {e.get('status','')}")
        before=sensors.snapshot(b,image,'baseline',emit,**kw)
        after=sensors.snapshot(c,image,'candidate',emit,**kw)
        if inventory(b)!=entry['files'] or inventory(c)!=initial: raise RuntimeError('probe drift')
        report[key]=sensors.compare(before,after)
    result={'projects':report,'execution_authorized':False,'integration_verified':False}
    (out/'multi-report.json').write_text(json.dumps(result,indent=2))
    return result


def rollback(out):
    """Restore all candidates from baseline, retaining failed tree for inspection."""
    out=Path(out).resolve(); manifest=json.loads((out/'multi-manifest.json').read_text())
    for key,entry in manifest.items():
        if inventory(out/'baseline'/key)!=entry['files']: raise RuntimeError('baseline drift')
    stage=out/'restore-stage'; failed=out/'failed-candidate'; candidate=out/'candidate'
    if stage.exists() or failed.exists(): raise ValueError('restore artifacts already exist')
    shutil.copytree(out/'baseline',stage,symlinks=True)
    for key,entry in manifest.items():
        if inventory(stage/key)!=entry['files']: raise RuntimeError('restore mismatch')
    candidate.rename(failed)
    try: stage.rename(candidate)
    except BaseException:
        failed.rename(candidate); raise
    Events(out/'events.jsonl','refactor-001').emit('architecture','All candidate projects restored; failed tree retained',kind='ROLLBACK_COMPLETED')
    return {'restored':sorted(manifest),'execution_authorized':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('prepare','compare','rollback'):
        a=sub.add_parser(cmd); a.add_argument('--out',required=True)
        if cmd=='prepare': a.add_argument('--projects',required=True)
        if cmd=='compare': a.add_argument('--image',required=True)
    a=p.parse_args(argv)
    result=prepare(json.loads(Path(a.projects).read_text()),a.out) if a.command=='prepare' else compare(a.out,a.image) if a.command=='compare' else rollback(a.out)
    print(json.dumps(result,indent=2)); return 0

if __name__=='__main__': raise SystemExit(main())
