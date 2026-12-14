"""Commit-level SQLite cache. Reachability is recomputed on every run."""
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from . import git, scan
from .ast_cache import SymbolCache

SCHEMA = 'scan-v1-python-' + str(sys.version_info[:2])

def cached_scan(repo, database, all_refs=False):
    repo = Path(repo).resolve()
    # Shallow boundaries and replacement objects can change commit interpretation.
    if git(repo, 'rev-parse', '--is-shallow-repository').strip() == 'true' or git(repo, 'replace').strip():
        return list(scan(repo, all_refs=all_refs)), {'cache_bypassed': True}
    refs = git(repo, 'log', '--no-merges', '--reverse', '--format=%H', '--all' if all_refs else 'HEAD').splitlines()
    key = str(repo)
    with closing(sqlite3.connect(database, timeout=30)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS history (repo TEXT, version TEXT, sha TEXT, payload TEXT, PRIMARY KEY(repo,version,sha))')
        ast_cache = SymbolCache(db)
        existing = dict(db.execute('SELECT sha,payload FROM history WHERE repo=? AND version=?', (key,SCHEMA)))
        missing = set(refs) - existing.keys()
        rows = {}
        for sha in refs:
            if sha in missing:
                row = next(scan(repo, revisions=[sha], symbol_parser=ast_cache))
                rows[sha] = row
            else:
                rows[sha] = json.loads(existing[sha])
        ast_cache.flush()
        db.executemany('INSERT OR REPLACE INTO history VALUES (?,?,?,?)', [(key,SCHEMA,s,json.dumps(rows[s])) for s in missing])
    return [rows[s] for s in refs], {'hits':len(refs)-len(missing),'misses':len(missing),'unreachable_cached':len(existing.keys()-set(refs)), 'ast_hits':ast_cache.hits, 'ast_misses':ast_cache.misses}
