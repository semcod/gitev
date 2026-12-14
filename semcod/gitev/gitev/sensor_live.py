"""Observe two trusted workspace snapshots using existing Docker probes."""
import argparse
import json
from pathlib import Path
from . import sensors, sensor_policy
from .live import Events


def observe(before, after, image, events, *, runner=None):
    def emit(event):
        events.emit('logs', f"{event['phase']} {event['sensor']} {event['event']} {event.get('status','')}", kind='SENSOR_'+event['event'].upper())
    kwargs = {} if runner is None else {'runner': runner}
    a = sensors.snapshot(before, image, 'before', emit, **kwargs)
    b = sensors.snapshot(after, image, 'after', emit, **kwargs)
    diff = sensors.compare(a,b)
    packet = sensor_policy.packet(diff)
    for change in diff['changes']:
        events.emit('logs', f"{change['sensor']}: {change['classification']}", kind='SENSOR_DIFF')
    complete = packet['facts']['EVIDENCE_COMPLETE']
    baseline_ok = all(p['status']=='pass' for p in a['probes'].values())
    trigger = 'EVIDENCE_REQUIRED' if not complete else 'BASELINE_FAILED' if not baseline_ok else 'REGRESSION_DETECTED' if diff['llm_candidate'] else 'NO_REGRESSION_DETECTED'
    events.emit('policy', trigger+'; policy not evaluated; execution blocked', kind=trigger)
    events.emit('models','D1 / Qwen3 not invoked; diagnostic packet prepared')
    return {'before':a,'after':b,'diff':diff,'policy':packet,'trigger':trigger,'execution_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','image','events','out'): p.add_argument('--'+key,required=True)
    p.add_argument('--trace',default='sensor-001'); a=p.parse_args()
    out=Path(a.out)
    for root in (a.before,a.after):
        if out.resolve().is_relative_to(Path(root).resolve()) or Path(a.events).resolve().is_relative_to(Path(root).resolve()): p.error('outputs must be outside observed trees')
    out.mkdir(mode=0o700,exist_ok=False)
    result=observe(a.before,a.after,a.image,Events(a.events,a.trace))
    with (out/'diagnostics.json').open('x') as f: json.dump(result,f,indent=2)
    print(result['trigger'])
    return 0 if result['trigger']=='NO_REGRESSION_DETECTED' else 1

if __name__=='__main__': raise SystemExit(main())
