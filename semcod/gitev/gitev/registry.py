"""Append-only observations of advisory hypotheses, stored locally."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def store(path, decisions):
    with sqlite3.connect(path) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS observations (
            id TEXT PRIMARY KEY, hypothesis_id TEXT NOT NULL, entity TEXT NOT NULL,
            observed_at TEXT NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL)''')
        db.execute('CREATE INDEX IF NOT EXISTS obs_hyp ON observations(hypothesis_id, observed_at)')
        for record in decisions:
            proposal = record.get('proposal', {})
            hypothesis_id = digest([record['entity'], proposal.get('decision', 'collect_evidence')])
            payload = dict(record, hypothesis_id=hypothesis_id)
            payload['counterarguments'] = list((record.get('falsification') or {}).get('counterevidence', []))
            payload['authorized'] = False
            db.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?)', (
                digest(payload), hypothesis_id, record['entity'], datetime.now(timezone.utc).isoformat(),
                record.get('policy_status', 'unknown'), canonical(payload)))


def history(path, entity=None):
    with sqlite3.connect(path) as db:
        query = 'SELECT payload FROM observations'
        args = ()
        if entity is not None:
            query += ' WHERE entity = ?'; args = (entity,)
        return [json.loads(row[0]) for row in db.execute(query+' ORDER BY observed_at, id', args)]
