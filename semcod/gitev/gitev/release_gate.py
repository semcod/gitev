"""Fail-closed release review. Local reports are not authenticated evidence."""
import argparse
import json
import os
import stat
import time
from pathlib import Path

REQUIRED = ('gitev', 'recipe_e2e_fixture', 'uriops', 'refactoring',
            'native_container', 'native_d1', 'native_qwen3', 'native_urtlog',
            'native_uribus', 'policy_enforcement', 'supply_chain', 'epoch_binding')

_MAX_ARTIFACT_BYTES = 4 * 1024 * 1024
_MAX_TRUST_BYTES = 65536


def _read_regular_bytes(path, *, max_bytes=_MAX_ARTIFACT_BYTES):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
            raise ValueError('regular bounded file required')
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError('file exceeds size limit')
    return data


def _load_private_trust(trust_file):
    fd = os.open(trust_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'r', encoding='utf-8') as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_nlink != 1
                or info.st_size > _MAX_TRUST_BYTES):
            raise ValueError('private trust file required')
        raw = json.loads(stream.read(_MAX_TRUST_BYTES + 1))
    if not isinstance(raw, dict) or not raw:
        raise ValueError('invalid trust registry')
    trust = {}
    for sender, hex_key in raw.items():
        if not isinstance(sender, str) or not sender or not isinstance(hex_key, str):
            raise ValueError('invalid trust key entry')
        key = bytes.fromhex(hex_key)
        if len(key) < 32:
            raise ValueError('invalid trust key length')
        trust[sender] = key
    return trust


def _read_json(path, expected_type):
    value = json.loads(_read_regular_bytes(path).decode('utf-8'))
    if not isinstance(value, expected_type):
        raise ValueError(f'expected {expected_type.__name__}')
    return value


def review(report):
    checks = report.get('checks', {})
    if not isinstance(checks, dict):
        raise ValueError('invalid checks')
    missing = [key for key in REQUIRED if not isinstance(checks.get(key), dict)
               or checks[key].get('status') != 'PASS']
    return {'schema': 'gitev.release-review.v1', 'missing_checks': missing,
            'blockers': ['authenticated_evidence_verifier_unavailable'],
            'status': 'blocked', 'production_ready': False,
            'publication_authorized': False}


def review_authenticated_files(manifest_path, expected_digest, envelopes_path,
                               trust_file, scopes_path, challenge_path,
                               artifacts_dir, *, db, now=None, max_age=300):
    from .release_evidence import review_authenticated

    try:
        manifest = _read_regular_bytes(manifest_path)
        trust = _load_private_trust(trust_file)
        envelopes = _read_json(envelopes_path, list)
        scopes = _read_json(scopes_path, dict)
        challenge = _read_json(challenge_path, dict)
        artifacts_root = Path(artifacts_dir)
        dir_info = os.lstat(artifacts_root)
        if stat.S_ISLNK(dir_info.st_mode) or not stat.S_ISDIR(dir_info.st_mode):
            raise ValueError('artifacts directory must not be a symlink')
        artifacts = {}
        for check in REQUIRED:
            candidate = artifacts_root / f'{check}.json'
            if os.path.lexists(candidate):
                artifacts[check] = _read_regular_bytes(candidate)
    except (OSError, UnicodeDecodeError, ValueError, TypeError, KeyError):
        return {'schema': 'gitev.release-review.v1', 'status': 'blocked',
                'blockers': ['invalid_trust_or_evidence'],
                'production_ready': False, 'publication_authorized': False}

    effective_now = int(time.time()) if now is None else now
    result = review_authenticated(
        manifest, expected_digest, envelopes, trust, scopes, challenge,
        artifacts, db=db, now=effective_now, max_age=max_age,
    )
    return dict(result, production_ready=False, publication_authorized=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report')
    p.add_argument('--manifest')
    p.add_argument('--expected-digest')
    p.add_argument('--envelopes')
    p.add_argument('--trust-file')
    p.add_argument('--scopes')
    p.add_argument('--challenge')
    p.add_argument('--artifacts-dir')
    p.add_argument('--db')
    p.add_argument('--now', type=int)
    p.add_argument('--max-age', type=int)
    a = p.parse_args(argv)

    auth_required = (
        a.manifest, a.expected_digest, a.envelopes, a.trust_file,
        a.scopes, a.challenge, a.artifacts_dir, a.db,
    )
    auth_any = any(v is not None for v in (*auth_required, a.now, a.max_age))

    if a.report is not None:
        if auth_any:
            p.error('--report cannot be combined with authenticated evidence arguments')
        print(json.dumps(review(json.loads(Path(a.report).read_text())), indent=2))
        return 1

    if not all(v is not None for v in auth_required):
        p.error('provide either --report or all authenticated evidence arguments')

    result = review_authenticated_files(
        a.manifest, a.expected_digest, a.envelopes, a.trust_file,
        a.scopes, a.challenge, a.artifacts_dir,
        db=a.db, now=a.now, max_age=300 if a.max_age is None else a.max_age,
    )
    print(json.dumps(result, indent=2))
    return 0 if result.get('status') == 'review_only' else 1


if __name__ == '__main__':
    raise SystemExit(main())
