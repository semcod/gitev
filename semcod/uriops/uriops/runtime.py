"""Restricted, inert-to-caller extraction experiment on disposable fixture code."""
import ast
import hashlib
import json
from pathlib import Path
from uuid import uuid4

URI = 'proc://uriops/refactor/fixture-extract/v1'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def experiment(out, *, runtime=None, emit=lambda *a, **k: None):
    # Only generated fixtures are executable inputs. Never execute user repositories.
    out = Path(out).absolute()
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    source = out/'semcod'/'project-a'; target = out/'semcod'/'parser'
    source.mkdir(parents=True); target.mkdir(parents=True)
    old = 'def parse(x):\n    return x + 1\n\ndef connect():\n    return True\n'
    src = source/'core.py'; dst = target/'core.py'
    src.write_text(old)
    def snapshot():
        return {str(p.relative_to(out)):sha(p.read_bytes()) for p in sorted(out.glob('semcod/*/*.py'))}
    baseline = snapshot()
    emit('architecture','Fixture baseline: project-a/core.py::parse')
    emit('logs','Baseline captured; fixture behavior x+1')
    if runtime is None:
        from uribus import UriBus, UrtLogStore
        runtime = UriBus, UrtLogStore
    Bus, Store = runtime
    args = {'baseline':baseline,'symbol':'parse'}
    box = []
    def handler(arguments, envelope):
        if arguments != args or snapshot() != baseline or box:
            raise ValueError('stale or repeated request')
        node = ast.parse(old).body[0]
        code = ast.get_source_segment(old,node)+'\n'
        emit('policy','Fixture extraction started; no publication authority')
        dst.write_text(code)
        src.write_text(old.split('\n\n',1)[1])
        emit('architecture','Observed: - project-a/core.py::parse + parser/core.py::parse')
        # Execute only the exact generated fixture, not arbitrary repository code.
        if dst.read_text() != code: raise ValueError('fixture drift')
        ns = {}; exec(compile(code,'fixture','exec'),{'__builtins__':{}},ns)
        if not all(ns['parse'](x)==x+1 for x in range(-10,11)):
            raise ValueError('fixture regression')
        result = {'snapshot':snapshot(),'fixture_tests':21,'publication_authorized':False}
        box.append(result)
        return result
    from contextlib import closing
    try:
        with closing(Store(out/'bus-state')) as store, closing(Bus(store)) as bus:
            bus.register_handler(URI,handler,allowed_roles=('fixture-operator',))
            receipt = bus.call(URI,args,actor='local:fixture',roles=('fixture-operator',),idempotency_key=uuid4().hex)
            if len(box)!=1 or receipt.get('result')!=box[0] or not all(receipt.get(k) for k in ('plan_event_id','log_event_id')):
                raise RuntimeError('invalid receipt')
        emit('policy','Fixture receipt received; publication blocked',kind='BUS_PLAN_RECEIPT',process_uri=URI,plan_event_id=receipt['plan_event_id'],log_event_id=receipt['log_event_id'])
        return {'result':box[0],'plan_event_id':receipt['plan_event_id'],'log_event_id':receipt['log_event_id']}
    except Exception:
        src.write_text(old); dst.unlink(missing_ok=True)
        emit('logs','Fixture restored after failure')
        raise
