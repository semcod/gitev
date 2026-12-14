"""Durable, single-ledger deduplication for authenticated read-only jobs."""
import json
import sqlite3
from contextlib import closing
from .mesh_analysis import digest, execute, aggregate
from .mesh_auth import verify, sign


class TransactionPending(RuntimeError):
    pass


def run_once(db, principal, job, handler):
    body = {k: job[k] for k in ('project', 'commit', 'operation')}
    if set(job) != set(body) | {'job_id'} or job['job_id'] != digest(body) or body['operation'] != 'proc://gitev/history/analyze/v1':
        raise ValueError('invalid job')
    tx = digest([principal, job['job_id']])
    contract = json.dumps(job, sort_keys=True, separators=(',', ':'))
    with closing(sqlite3.connect(db, timeout=30)) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS mesh_tx (id TEXT PRIMARY KEY, contract TEXT NOT NULL, state TEXT NOT NULL, result TEXT)')
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            row = conn.execute('SELECT contract,state,result FROM mesh_tx WHERE id=?', (tx,)).fetchone()
            if row:
                if row[0] != contract:
                    raise ValueError('conflicting contract')
                if row[1] != 'completed':
                    raise TransactionPending(row[1])
                result = json.loads(row[2])
                aggregate([job], [result])
                return result
            conn.execute('INSERT INTO mesh_tx VALUES (?,?,?,NULL)', (tx, contract, 'running'))
        try:
            result = handler(job)
            aggregate([job], [result])
        except Exception:
            with conn:
                conn.execute("UPDATE mesh_tx SET state='failed' WHERE id=?", (tx,))
            raise
        with conn:
            conn.execute("UPDATE mesh_tx SET state='completed',result=? WHERE id=?", (json.dumps(result, allow_nan=False), tx))
        return result


def worker_once(root, db, envelope, trust, worker_id, response_key, now=None):
    job = verify(envelope, trust, worker_id, 'job', now)
    result = run_once(db, envelope['sender'], job, lambda j: execute(root, j))
    return sign(result, response_key, worker_id, envelope['sender'], 'receipt', now)
