"""Authenticated read-only mesh envelopes; transport independent."""
import hashlib
import hmac
import json
import time
from .mesh_analysis import execute, aggregate


def sign(payload, key, sender, audience, kind, now=None):
    if len(key) < 32 or not sender or not audience:
        raise ValueError('invalid credentials')
    body = dict(payload=payload, sender=sender, audience=audience,
                kind=kind, issued_at=int(time.time() if now is None else now))
    return dict(body, mac=_mac(body, key))


def _mac(body, key):
    return hmac.new(key, json.dumps(body, sort_keys=True, separators=(',', ':'),
                    allow_nan=False).encode(), hashlib.sha256).hexdigest()


def verify(envelope, trust, audience, kind, now=None, max_age=60):
    if set(envelope) != {'payload','sender','audience','kind','issued_at','mac'}:
        raise ValueError('invalid envelope')
    body = {k:v for k,v in envelope.items() if k != 'mac'}
    key = trust.get(body['sender'])
    if not key or len(key)<32 or not hmac.compare_digest(_mac(body,key), envelope['mac']):
        raise ValueError('authentication failed')
    age = (time.time() if now is None else now)-body['issued_at']
    if body['audience'] != audience or body['kind'] != kind or not 0 <= age <= max_age:
        raise ValueError('invalid audience, kind or freshness')
    return body['payload']


def worker(root, envelope, trust, worker_id, response_key, now=None):
    job = verify(envelope, trust, worker_id, 'job', now)
    result = execute(root, job)
    return sign(result, response_key, worker_id, envelope['sender'], 'receipt', now)


def collect(job, envelope, trust, coordinator, expected_worker, now=None):
    if envelope.get('sender') != expected_worker:
        raise ValueError('unexpected worker')
    result = verify(envelope, trust, coordinator, 'receipt', now)
    aggregate([job], [result])
    return result
