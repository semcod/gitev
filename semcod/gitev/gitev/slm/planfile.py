"""Export observations for one worker-bound GitEv SLM run."""

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ..fingerprints import digest_json_strict
from .plan import read
from .preview import verified_request
from .run import run

HARNESS = 'semcod/gitev'
BINDING_SCHEMA = 'gitev.planfile-run/v1'
EVENT_SCHEMA = 'gitev.planfile-event/v1'
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:/@+\-]{0,159}')
REPOSITORY = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+')
DIGEST = re.compile(r'[0-9a-f]{64}')


@dataclass(frozen=True)
class RunBinding:
    repository: str
    ticket_id: str
    run_id: str
    session_id: str
    actor: str
    claim_run_id: str
    pin: str
    slice_urn: str
    path: str

    @classmethod
    def load(cls, path):
        path = Path(path)
        data = json.loads(read(path.parent, path.name, limit=8192))
        if not isinstance(data, dict) or data.pop('schema', None) != BINDING_SCHEMA:
            raise ValueError('invalid Planfile run binding schema')
        if set(data) != set(cls.__dataclass_fields__) or any(not isinstance(value, str) for value in data.values()):
            raise ValueError('invalid Planfile run binding fields')
        for name in ('ticket_id', 'run_id', 'session_id', 'actor', 'claim_run_id'):
            if not IDENTIFIER.fullmatch(data[name]):
                raise ValueError(f'invalid Planfile run binding {name}')
        if not REPOSITORY.fullmatch(data['repository']) or not DIGEST.fullmatch(data['pin']):
            raise ValueError('invalid Planfile repository or plan pin')
        return cls(**data)

    def event(self, kind, **metadata):
        identity = digest_json_strict([self.repository, self.ticket_id, self.run_id, kind])
        event = {
            'event_id': f'gitev:{identity}', 'run_id': self.run_id, 'session_id': self.session_id,
            'claim_run_id': self.claim_run_id, 'actor': self.actor, 'kind': kind,
            'occurred_at': datetime.now(timezone.utc).isoformat(), **metadata,
        }
        return {'schema': EVENT_SCHEMA, 'repository': self.repository, 'ticket_id': self.ticket_id, 'event': event}


def _append(stream, record):
    stream.write(json.dumps(record, separators=(',', ':')) + '\n')
    stream.flush()
    os.fsync(stream.fileno())
    return record['event']['event_id']


def observed_run(root, bundle, pin, replies, *, binding_path, events_path, model, url,
                 num_predict=1024, timeout=300, only=None, escalate=()):
    """Record generation evidence without mutating the ticket or its source checkout."""
    binding = RunBinding.load(binding_path)
    if pin != binding.pin or (only is not None and only != binding.slice_urn):
        raise ValueError('Planfile binding does not match the requested plan or slice')
    job, _ = verified_request(root, bundle, pin, binding.slice_urn)
    if job['path'] != binding.path:
        raise ValueError('Planfile binding does not match the verified source file')
    if not IDENTIFIER.fullmatch(model) or any(not IDENTIFIER.fullmatch(name) for name in escalate):
        raise ValueError('invalid model identifier for Planfile evidence')

    descriptor = os.open(events_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        runtime = {'harness': HARNESS, 'requested_model': model}
        previous = _append(stream, binding.event('started', runtime=runtime))
        try:
            receipt = run(root, bundle, pin, replies, model=model, url=url, num_predict=num_predict,
                          timeout=timeout, only=binding.slice_urn, escalate=escalate)
        except (OSError, ValueError, SyntaxError):
            _append(stream, binding.event('finished', caused_by=previous, outcome='failed',
                                          reason_code='generation_error'))
            raise
        result, = receipt['jobs']
        status = result['status']
        if status in {'written', 'rejected', 'incomplete'}:
            previous = _append(stream, binding.event('model_observed', caused_by=previous,
                                                    runtime={**runtime, 'model': result['model']}))
        outcome = {'written': 'succeeded', 'kept': 'blocked'}.get(status, 'failed')
        _append(stream, binding.event('finished', caused_by=previous, outcome=outcome,
                                      reason_code=f'generation_{status}'))
    return receipt
