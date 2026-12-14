"""Single-use local execution grant; separate from release evidence."""
import sqlite3
import time
from pathlib import Path
from .mesh_auth import verify
from .fingerprints import digest_json_strict
from .four_state import inventory
from .executor_policy import LocalPolicy


def binding(plan, projects, policy, image, suite, roots, engine):
    LocalPolicy(policy, plan, projects)
    return digest_json_strict(dict(plan=plan, policy=policy, image=image,
        engine=engine, roots=roots, suite=inventory(Path(suite).resolve(strict=True)),
        projects={k: dict(path=str(Path(v).resolve(strict=True)), files=inventory(Path(v))) for k,v in projects.items()}))


def authorize(envelope, trust, db, expected, *, now=None):
    now = int(time.time()) if now is None else now
    payload = verify(envelope, trust, 'recipe-executor', 'execution-grant', now, 300)
    if set(payload) != {'binding', 'nonce'} or payload['binding'] != expected:
        raise ValueError('execution binding mismatch')
    nonce = payload['nonce']
    if not isinstance(nonce,str) or len(nonce)!=64 or any(c not in '0123456789abcdef' for c in nonce):
        raise ValueError('invalid nonce')
    try:
        with sqlite3.connect(db, timeout=5) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS execution_grants (nonce TEXT PRIMARY KEY, binding TEXT NOT NULL)')
            conn.execute('INSERT INTO execution_grants VALUES (?,?)', (nonce, expected))
    except sqlite3.Error as exc:
        raise ValueError('execution grant replay or ledger unavailable') from exc
    return {'binding':expected,'nonce_consumed':True,'publication_authorized':False}
