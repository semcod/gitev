"""Append-only architecture observations, with reproducible convergence reports."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from .convergence import compare


from .fingerprints import digest_json_strict as digest


def append(db, baseline, candidate, expected, aliases=None):
    payload = dict(baseline=baseline, candidate=candidate, expected=expected, aliases=aliases or {})
    report = compare(**payload)
    key = digest(payload)
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS observations (seq INTEGER PRIMARY KEY, key TEXT UNIQUE, body TEXT NOT NULL, previous TEXT NOT NULL, checksum TEXT NOT NULL)')
        conn.execute('BEGIN IMMEDIATE')
        rows = _read(conn)
        if any(r['key'] == key for r in rows):
            return key
        previous = rows[-1]['checksum'] if rows else ''
        body = dict(payload=payload, report=report)
        checksum = digest([previous, key, body])
        conn.execute('INSERT INTO observations(key,body,previous,checksum) VALUES (?,?,?,?)', (key,json.dumps(body),previous,checksum))
    return key


def _read(conn):
    result = []
    previous = ''
    for key, raw, parent, checksum in conn.execute('SELECT key,body,previous,checksum FROM observations ORDER BY seq'):
        body = json.loads(raw)
        if parent != previous or key != digest(body['payload']) or checksum != digest([parent,key,body]) or body['report'] != compare(**body['payload']):
            raise ValueError('inconsistent architecture history')
        result.append(dict(key=key, checksum=checksum, **body))
        previous = checksum
    return result


def history(db):
    with sqlite3.connect(db) as conn:
        rows = _read(conn)
    return dict(observations=[dict(key=r['key'], checksum=r['checksum'], target_sha256=digest([r['payload']['expected'],r['payload']['aliases'].get('expected',{})]), **r['report']) for r in rows], execution_authorized=False, publication_authorized=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db', required=True)
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('append')
    for name in ('baseline','candidate','expected','aliases'):
        a.add_argument('--'+name, type=Path, required=name!='aliases')
    sub.add_parser('history')
    args = p.parse_args()
    if args.command == 'append':
        print(json.dumps({'key':append(args.db, *(json.loads(getattr(args,k).read_text()) for k in ('baseline','candidate','expected')), aliases=json.loads(args.aliases.read_text()) if args.aliases else None)}))
    else:
        print(json.dumps(history(args.db), indent=2))

if __name__ == '__main__': main()
