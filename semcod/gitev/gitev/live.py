"""Read-only console projections for real registry snapshots and CI events."""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path

class Events:
    def __init__(self, path, trace):
        self.path = Path(path); self.trace = trace
    def emit(self, panel, message, **metadata):
        # Only structured summaries, never raw subprocess output or prompts.
        record = dict(panel=panel, trace_id=self.trace, message=str(message)[:1800], timestamp=time.time())
        record.update({k:v for k,v in metadata.items() if k in {"kind","process_uri","plan_event_id","log_event_id","call_id","model","provenance","eval_count","prompt_eval_count","total_duration"}})
        data = (json.dumps(record, ensure_ascii=True)+'\n').encode()
        fd = os.open(self.path, os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW, 0o600)
        try:
            if os.write(fd, data) != len(data): raise OSError('partial event write')
        finally: os.close(fd)


def architecture(snapshot, target=None):
    current = {x['project'] for x in snapshot['inventory']}
    edges = {tuple(x) for x in snapshot['dependency_graph']['edges']}
    lines = ['CURRENT epoch '+snapshot['revision'][:12]]
    lines += ['  '+p for p in sorted(current)]
    lines += ['  '+a+' -> '+b for a,b in sorted(edges)]
    if target is None: return lines+['TARGET: not supplied']
    desired = set(target['projects']); wanted = {tuple(x) for x in target['edges']}
    lines += ['TARGET (declared, not verified)']+['  '+p for p in sorted(desired)]
    lines += ['  '+a+' -> '+b for a,b in sorted(wanted)]
    lines += ['DIFF']+['  + '+p for p in sorted(desired-current)]+['  - '+p for p in sorted(current-desired)]
    lines += ['  + '+a+' -> '+b for a,b in sorted(wanted-edges)]+['  - '+a+' -> '+b for a,b in sorted(edges-wanted)]
    return lines


def run(root, out, events, target=None):
    from uriops.refresh import refresh
    root=Path(root).resolve(); out=Path(out).resolve()
    if events.path.resolve().is_relative_to(root): raise ValueError('event file must be outside workspace')
    def update(phase):
        events.emit('logs', phase+' registry refresh started')
        result=refresh(root,out)
        snapshot=json.loads((out/'current.json').read_text())
        if snapshot['revision'] != result['revision']: raise RuntimeError('concurrent registry update')
        for line in architecture(snapshot,target): events.emit('architecture',line)
        events.emit('policy','Registry epoch '+result['revision'][:12]+'; execution authority not evaluated')
        events.emit('logs',phase+' refresh complete; records='+str(result['records']))
    update('PRE-CI')
    events.emit('models','D1 / Qwen3: not invoked by this CI observer')
    code=1
    try:
        events.emit('logs','CI tests started')
        code=subprocess.call(['make','test'],cwd=root)
        events.emit('logs','CI tests exit='+str(code))
    finally: update('POST-CI')
    return code


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('root','out','events','trace'): p.add_argument('--'+arg,required=True)
    p.add_argument('--target'); a=p.parse_args()
    target=json.loads(Path(a.target).read_text()) if a.target else None
    raise SystemExit(run(a.root,a.out,Events(a.events,a.trace),target))

if __name__=='__main__': main()
