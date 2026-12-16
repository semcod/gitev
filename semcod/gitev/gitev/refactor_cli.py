"""Unified read-only refactoring assessment; never applies a patch."""
import argparse
import json
from pathlib import Path
from .live import Events, architecture
from . import stream
from .decision import MODEL


def run(root, source, target, out, image, *, port=11434, budget=0,
        decision_model=MODEL, generation_model='qwen3.5:4b', fallback_model='qwen3:8b'):
    from uriops.refresh import refresh
    from uriops.epoch import validate_epoch, projects
    root, source, target, out = [Path(p).resolve() for p in (root,source,target,out)]
    known={p.resolve() for _,p in projects(root)}
    if source==target or not {source,target}<=known or out.is_relative_to(root):
        raise ValueError('distinct workspace projects and external output required')
    if decision_model!=MODEL or generation_model not in stream.MODELS or fallback_model not in stream.MODELS or budget not in (0,1):
        raise ValueError('unsupported model or advisory budget')
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    events=Events(out/'events.jsonl','refactor-001')
    events.emit('logs','Assessment started; source and target are distinct projects, not equivalent snapshots')
    events.emit('models',f'Configured {decision_model}, {generation_model}, {fallback_model}')
    result=refresh(root,out/'registry')
    path=out/'registry/current.json'; snap=json.loads(path.read_text())
    for line in architecture(snap): events.emit('architecture',line)
    # Separate probes: different repositories are not a valid regression baseline.
    from .sensors import snapshot
    def emit(e): events.emit('logs',f"{e['phase']} {e['sensor']} {e['event']} {e.get('status','')}")
    a=snapshot(source,image,'source',emit); b=snapshot(target,image,'target',emit)
    validate_epoch(json.loads(path.read_text()),result['revision'],root)
    report={'source':str(source),'target':str(target),'registry_revision':result['revision'],
            'source_sensors':a,'target_sensors':b,'status':'assessment_only','execution_authorized':False,
            'decision':'not_invoked_distinct_projects','generation':'not_invoked'}
    events.emit('policy','Assessment only; comparable baseline/candidate required before D1')
    (out/'report.json').write_text(json.dumps(report,indent=2))
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','source','target','out','image'): p.add_argument('--'+k,required=True)
    p.add_argument('--decision-model',default=MODEL); p.add_argument('--generation-model',default='qwen3.5:4b'); p.add_argument('--fallback-model',default='qwen3:8b'); p.add_argument('--port',type=int,default=11434); p.add_argument('--budget',type=int,default=0)
    a=p.parse_args(argv); result=run(**vars(a)); print(json.dumps({k:v for k,v in result.items() if not k.endswith('_sensors')},indent=2))
    return 0 if all(p['status']=='pass' for side in ('source_sensors','target_sensors') for p in result[side]['probes'].values()) else 2
