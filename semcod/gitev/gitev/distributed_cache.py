"""Transport-neutral exchange of trusted AST cache entries."""
import argparse
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from .ast_cache import VERSION, SymbolCache


from .fingerprints import digest_json_strict as digest


def export_cache(db):
    SymbolCache(db)
    entries = [dict(content_sha256=k, symbols=json.loads(v)) for k,v in db.execute('SELECT digest,payload FROM ast_symbols WHERE version=? ORDER BY digest', (VERSION,))]
    body = dict(schema='gitev.ast.exchange.v1', version=VERSION, entries=entries)
    return dict(body, sha256=digest(body))


def import_cache(db, bundle, *, trusted=False):
    if not trusted:
        raise ValueError('explicit trust in producer required')
    body = {k:v for k,v in bundle.items() if k != 'sha256'}
    if set(body) != {'schema','version','entries'} or body['schema'] != 'gitev.ast.exchange.v1' or body['version'] != VERSION or bundle.get('sha256') != digest(body):
        raise ValueError('invalid bundle or incompatible parser')
    rows = {}
    for entry in body['entries']:
        k, v = entry['content_sha256'], entry['symbols']
        if not re.fullmatch('[0-9a-f]{64}', k) or not isinstance(v, dict) or not all(isinstance(a,str) and isinstance(b,str) for a,b in v.items()) or k in rows:
            raise ValueError('invalid or duplicate cache entry')
        rows[k] = v
    SymbolCache(db)
    inserted = reused = 0
    with db:
        db.execute('BEGIN IMMEDIATE')
        for k,v in rows.items():
            old = db.execute('SELECT payload FROM ast_symbols WHERE version=? AND digest=?',(VERSION,k)).fetchone()
            if old:
                if json.loads(old[0]) != v:
                    raise ValueError('conflicting cache entry')
                reused += 1
            else:
                db.execute('INSERT INTO ast_symbols VALUES (?,?,?)',(VERSION,k,json.dumps(v,sort_keys=True)))
                inserted += 1
    return dict(inserted=inserted,reused=reused,authenticated=False,execution_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True)
    s=p.add_subparsers(dest='command',required=True)
    s.add_parser('export')
    a=s.add_parser('import'); a.add_argument('--bundle',required=True); a.add_argument('--trust-producer',action='store_true')
    args=p.parse_args()
    with closing(sqlite3.connect(args.db,timeout=30)) as db:
        result=export_cache(db) if args.command=='export' else import_cache(db,json.loads(Path(args.bundle).read_text()),trusted=args.trust_producer)
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
