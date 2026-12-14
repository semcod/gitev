"""Prepare four independent working-tree copies; never execute project code on host."""
import argparse
import hashlib
import json
import os
import shutil
import stat
from pathlib import Path
from .live import Events
from . import sensors

EXCLUDED = {'.git', '__pycache__', '.venv', 'node_modules', '.pytest_cache'}

def inventory(root):
    result = {}
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
        for name in dirs + sorted(files):
            p = Path(base) / name
            if name in EXCLUDED: continue
            mode = p.lstat().st_mode
            if stat.S_ISDIR(mode): continue
            if not stat.S_ISREG(mode): raise ValueError(f'unsupported file: {p.relative_to(root)}')
            result[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result

def prepare(source, target, out):
    source, target = [Path(p).resolve(strict=True) for p in (source,target)]
    out = Path(out).resolve()
    if not all(p.is_dir() for p in (source,target)) or any(a.is_relative_to(b) for a,b in ((source,target),(target,source),(out,source),(out,target),(source,out),(target,out))):
        raise ValueError('distinct non-overlapping directories required')
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    events = Events(out/'events.jsonl','refactor-001')
    manifest = {}
    for side, original in [('source',source),('target',target)]:
        before = inventory(original)
        baseline = out/'baseline'/side
        candidate = out/'candidate'/side
        shutil.copytree(original,baseline,symlinks=True,ignore=shutil.ignore_patterns(*EXCLUDED))
        if inventory(baseline)!=before or inventory(original)!=before: raise RuntimeError('source drift during copy')
        shutil.copytree(baseline,candidate,symlinks=True)
        if inventory(candidate)!=before: raise RuntimeError('candidate copy mismatch')
        manifest[side] = {'original':str(original),'files':before}
        events.emit('architecture',f'{side}: {len(before)} files copied into baseline and candidate',kind='SNAPSHOT_CREATED')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    events.emit('policy','Four copies prepared; no publication authority')
    return manifest

def compare(out,image,runner=None):
    out=Path(out).resolve(); manifest=json.loads((out/'manifest.json').read_text()); events=Events(out/'events.jsonl','refactor-001'); report={}
    for side in ('source','target'):
        baseline=out/'baseline'/side; candidate=out/'candidate'/side
        if inventory(baseline)!=manifest[side]['files']: raise RuntimeError('baseline drift')
        before=inventory(candidate)
        def emit(e): events.emit('logs',f"{side} {e['phase']} {e['sensor']} {e.get('status','')}")
        kw={} if runner is None else {'runner':runner}
        a=sensors.snapshot(baseline,image,'baseline',emit,**kw); b=sensors.snapshot(candidate,image,'candidate',emit,**kw)
        if inventory(candidate)!=before or inventory(baseline)!=manifest[side]['files']: raise RuntimeError('snapshot drift during probes')
        report[side]={'diff':sensors.compare(a,b),'before':a,'after':b}
    report['execution_authorized']=False
    (out/'four-state-report.json').write_text(json.dumps(report,indent=2))
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('prepare'); b=sub.add_parser('compare')
    for k in ('source','target','out'): a.add_argument('--'+k,required=True)
    for k in ('out','image'): b.add_argument('--'+k,required=True)
    args=vars(p.parse_args(argv)); cmd=args.pop('command'); result=prepare(**args) if cmd=='prepare' else compare(**args)
    print(json.dumps(result,indent=2)); return 0

if __name__=='__main__': raise SystemExit(main())
