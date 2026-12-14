"""Verify release evidence against an independently supplied trust and challenge."""
import re
from .mesh_auth import verify
from .release_gate import REQUIRED

HEX = re.compile(r'[0-9a-f]{64}')


def assess(envelopes, trust, scopes, challenge, *, now, max_age=300):
    fields = {'transaction', 'source_sha256', 'registry_epoch', 'nonce'}
    if set(challenge) != fields or any(not isinstance(challenge[k], str) or not challenge[k] for k in fields):
        raise ValueError('invalid challenge')
    if any(not HEX.fullmatch(challenge[k]) for k in ('source_sha256', 'registry_epoch', 'nonce')):
        raise ValueError('invalid digest or nonce')
    accepted = set()
    errors = []
    for envelope in envelopes:
        try:
            payload = verify(envelope, trust, 'release-review', 'qualification', now, max_age)
            if set(payload) != fields | {'check', 'status', 'artifact_sha256'}:
                raise ValueError('invalid payload')
            if any(payload[k] != challenge[k] for k in fields):
                raise ValueError('challenge mismatch')
            check = payload['check']
            if check not in REQUIRED or check not in scopes.get(envelope['sender'], ()):
                raise ValueError('sensor scope mismatch')
            if check in accepted or payload['status'] != 'PASS' or not HEX.fullmatch(payload['artifact_sha256']):
                raise ValueError('duplicate or invalid result')
            accepted.add(check)
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            errors.append(str(exc))
    missing = sorted(set(REQUIRED) - accepted)
    return {'schema': 'gitev.authenticated-evidence.v1', 'accepted': sorted(accepted),
            'missing': missing, 'errors': errors, 'authenticated_complete': not missing and not errors,
            'production_ready': False, 'publication_authorized': False,
            'status': 'blocked' if missing or errors else 'review_only'}
