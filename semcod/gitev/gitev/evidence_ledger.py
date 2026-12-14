"""Durable, single-use evidence challenges for local review."""
import hashlib
import sqlite3
from .evidence_auth import assess


def assess_once(envelopes, trust, scopes, challenge, *, db, now, max_age=300, artifacts):
    envelopes = list(envelopes)
    result = assess(envelopes, trust, scopes, challenge, now=now, max_age=max_age)
    if not result['authenticated_complete']:
        return result
    def block(reason):
        return dict(result, status='blocked', authenticated_complete=False, errors=[reason])
    for envelope in envelopes:
        payload = envelope['payload']
        data = artifacts.get(payload['check'])
        if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != payload['artifact_sha256']:
            return block('artifact_missing_or_mismatch')
    try:
        with sqlite3.connect(db, timeout=5) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS consumed (nonce TEXT PRIMARY KEY, transaction_id TEXT NOT NULL, consumed_at INTEGER NOT NULL)')
            conn.execute('INSERT INTO consumed VALUES (?, ?, ?)', (challenge['nonce'], challenge['transaction'], now))
    except sqlite3.IntegrityError:
        return block('nonce_already_consumed')
    except sqlite3.Error:
        return block('ledger_unavailable')
    return dict(result, artifacts_verified=True, nonce_consumed=True)
