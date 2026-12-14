"""Read-only GitEv job handler using the public URIBus SDK."""
import argparse
import json
from contextlib import closing
from pathlib import Path
from .mesh_analysis import execute, aggregate

URI = 'proc://gitev/history/analyze/v1'
ROLE = 'gitev-reader'


def register(bus, root):
    root = Path(root).resolve()
    def handler(arguments, envelope):
        if set(arguments) != {'job'}:
            raise ValueError('expected job only')
        return execute(root, arguments['job'])
    bus.register_handler(URI, handler, allowed_roles=(ROLE,))


def dispatch(bus, job, actor):
    if not actor or job.get('operation') != URI:
        raise ValueError('invalid actor or operation')
    receipt = bus.call(URI, {'job': job}, actor=actor, roles=(ROLE,),
                       idempotency_key='gitev-history-'+job['job_id'])
    result = receipt['result']
    aggregate([job], [result])
    return {'receipt': result, 'plan_event_id': receipt['plan_event_id'],
            'log_event_id': receipt['log_event_id'], 'execution_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('root','job','state','actor'):
        p.add_argument('--'+key, required=True)
    a = p.parse_args()
    from uribus import UriBus, UrtLogStore
    job = json.loads(Path(a.job).read_text())
    with closing(UrtLogStore(a.state)) as store, closing(UriBus(store)) as bus:
        register(bus, a.root)
        print(json.dumps(dispatch(bus, job, a.actor), indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
