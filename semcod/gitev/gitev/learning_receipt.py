"""Persist delivery intent before contacting URTLog; never retry uncertain delivery."""
import hashlib
import json
import sqlite3
from .urt_receipt import publish


def observe_execution(report, state, principal, *, factory=None, ledger=None):
    if ledger is None:
        return _deliver(report, state, principal, factory)
    key = hashlib.sha256(json.dumps([str(state), principal, report], sort_keys=True, allow_nan=False).encode()).hexdigest()
    try:
        with sqlite3.connect(ledger) as db:
            db.execute('CREATE TABLE IF NOT EXISTS deliveries (id TEXT PRIMARY KEY, result TEXT NOT NULL)')
            pending = {'status':'delivery_unknown','retry_requires_reconciliation':True,'learning_authorized':False}
            cursor = db.execute('INSERT OR IGNORE INTO deliveries VALUES (?,?)', (key,json.dumps(pending)))
            if not cursor.rowcount:
                return json.loads(db.execute('SELECT result FROM deliveries WHERE id=?',(key,)).fetchone()[0])
        result = _deliver(report,state,principal,factory)
        with sqlite3.connect(ledger) as db:
            db.execute('UPDATE deliveries SET result=? WHERE id=?',(json.dumps(result),key))
        return result
    except (sqlite3.Error, OSError):
        return {'status':'delivery_unknown','retry_requires_reconciliation':True,'learning_authorized':False}


def _deliver(report,state,principal,factory):
    try:
        receipt = publish(report,state,principal,factory=factory)
    except Exception as exc:
        return {'status':'delivery_unknown','error_type':type(exc).__name__, 'retry_requires_reconciliation':True,'learning_authorized':False}
    return {'status':'recorded','receipt':receipt,'learning_authorized':False}
