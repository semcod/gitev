"""Persistent content-addressed symbol cache for trusted local databases."""
import hashlib
import json
import sqlite3
import sys
from . import symbols

VERSION = 'symbols-v1:' + sys.version

class SymbolCache:
    def __init__(self, db):
        self.db = db
        self.hits = self.misses = 0
        self.memory = {}
        db.execute('CREATE TABLE IF NOT EXISTS ast_symbols (version TEXT, digest TEXT, payload TEXT, PRIMARY KEY(version,digest))')

    def __call__(self, source):
        digest = hashlib.sha256(source.encode('utf-8')).hexdigest()
        if digest in self.memory:
            self.hits += 1
            return self.memory[digest]
        row = self.db.execute('SELECT payload FROM ast_symbols WHERE version=? AND digest=?', (VERSION,digest)).fetchone()
        if row is not None:
            self.hits += 1
            return json.loads(row[0])
        self.misses += 1
        result = symbols(source)
        self.memory[digest] = result
        return result

    def flush(self):
        self.db.executemany('INSERT OR IGNORE INTO ast_symbols VALUES (?,?,?)', [(VERSION,k,json.dumps(v,sort_keys=True)) for k,v in self.memory.items()])
