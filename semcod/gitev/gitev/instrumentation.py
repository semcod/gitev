"""Local URTLog-compatible evidence export; not native authenticated receipts."""
import json
import os
import uuid
from .urt_learning import digest, URI
from .learning import record


def emit_attempt(path, *, problem, environment, strategy, before, after, duration, outcome, decision):
    attempt = uuid.uuid4().hex
    record(problem, environment, strategy, before, after, duration, attempt)
    payload = dict(problem=problem, environment=environment, strategy=strategy,
                   before=before, after=after, duration_seconds=duration, attempt_id=attempt)
    sha = digest(payload)
    refs = {role: uuid.uuid4().hex for role in ('decision','patch','sensor')}
    def row(key, uri, metadata):
        return dict(event_id=key, kind='log', stage='completed', status='succeeded',
                    uri=uri, source='gitev', metadata=metadata,
                    provenance='local_observation_unverified')
    rows = [row(key, 'proc://gitev/experience/'+role+'/v1',
                {'gitev_evidence':dict(role=role, attempt_id=attempt,payload_sha256=sha),
                 'observation': {'decision':decision,'patch':outcome,'sensor':after}[role]})
            for role,key in refs.items()]
    rows.append(row(uuid.uuid4().hex, URI, {'gitev_learning':dict(refs=refs,payload=payload,sha256=sha)}))
    data = ''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows).encode()
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
    try:
        if os.write(fd,data)!=len(data): raise OSError('partial evidence write')
        os.fsync(fd)
    finally: os.close(fd)
    return attempt


def sensor_maps(report):
    before, after = {}, {}
    for side in ('source','target'):
        for c in report[side]['diff']['changes']:
            key = side+':'+c['sensor']
            if key in before: raise ValueError('duplicate sensor')
            before[key],after[key]=c['before'],c['after']
    return before,after
