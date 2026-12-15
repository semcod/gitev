import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gitev.mesh_auth import sign
from gitev.release_gate import REQUIRED, review


def _module_env():
    gitev_root = Path(__file__).resolve().parents[1]
    uriops_root = Path(__file__).resolve().parents[2] / 'uriops'
    return {**os.environ, 'PYTHONPATH': f'{gitev_root}{os.pathsep}{uriops_root}'}


def _write_auth_bundle(tmp_path):
    manifest_bytes = b'{"schema":"gitev.release-manifest.v1","files":{"a":"digest"}}'
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    challenge = {
        'transaction': 'release',
        'source_sha256': digest,
        'registry_epoch': 'a' * 64,
        'nonce': 'b' * 64,
    }
    key = b'x' * 32
    artifacts_dir = tmp_path / 'artifacts'
    artifacts_dir.mkdir()
    envelopes = []
    for check in REQUIRED:
        artifact = json.dumps({
            'check': check,
            'status': 'PASS',
            'manifest_sha256': digest,
            'registry_epoch': 'a' * 64,
        }).encode('utf-8')
        (artifacts_dir / f'{check}.json').write_bytes(artifact)
        envelopes.append(
            sign(
                {**challenge, 'check': check, 'status': 'PASS',
                 'artifact_sha256': hashlib.sha256(artifact).hexdigest()},
                key, 'sensor', 'release-review', 'qualification', now=100,
            )
        )

    manifest_path = tmp_path / 'manifest.json'
    manifest_path.write_bytes(manifest_bytes)
    envelopes_path = tmp_path / 'envelopes.json'
    envelopes_path.write_text(json.dumps(envelopes), encoding='utf-8')
    trust_path = tmp_path / 'trust.json'
    trust_path.write_text(json.dumps({'sensor': key.hex()}), encoding='utf-8')
    os.chmod(trust_path, 0o600)
    scopes_path = tmp_path / 'scopes.json'
    scopes_path.write_text(json.dumps({'sensor': list(REQUIRED)}), encoding='utf-8')
    challenge_path = tmp_path / 'challenge.json'
    challenge_path.write_text(json.dumps(challenge), encoding='utf-8')
    db_path = tmp_path / 'ledger.sqlite'
    return {
        'manifest': manifest_path,
        'digest': digest,
        'envelopes': envelopes_path,
        'trust': trust_path,
        'scopes': scopes_path,
        'challenge': challenge_path,
        'artifacts_dir': artifacts_dir,
        'db': db_path,
    }


def _run_gate_cli(args):
    return subprocess.run(
        [sys.executable, '-m', 'gitev.release_gate', *args],
        capture_output=True, text=True, env=_module_env(),
    )


def _auth_args(bundle):
    return [
        '--manifest', str(bundle['manifest']),
        '--expected-digest', bundle['digest'],
        '--envelopes', str(bundle['envelopes']),
        '--trust-file', str(bundle['trust']),
        '--scopes', str(bundle['scopes']),
        '--challenge', str(bundle['challenge']),
        '--artifacts-dir', str(bundle['artifacts_dir']),
        '--db', str(bundle['db']),
        '--now', '101',
    ]


def test_missing():
    assert review({})['missing_checks'] == list(REQUIRED)


def test_forged_pass_cannot_authorize():
    result = review({'checks': {k: {'status': 'PASS'} for k in REQUIRED}, 'production_ready': True})
    assert not result['missing_checks']
    assert not result['production_ready'] and not result['publication_authorized']


def test_invalid():
    with pytest.raises(ValueError):
        review({'checks': []})


def test_cli_legacy_report_always_blocked(tmp_path):
    report_path = tmp_path / 'forged-report.json'
    report_path.write_text(
        json.dumps({'checks': {k: {'status': 'PASS'} for k in REQUIRED}, 'production_ready': True}),
        encoding='utf-8',
    )
    proc = _run_gate_cli(['--report', str(report_path)])
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload['status'] == 'blocked'
    assert payload['production_ready'] is False
    assert payload['publication_authorized'] is False


def test_cli_authenticated_review_and_replay_block(tmp_path):
    bundle = _write_auth_bundle(tmp_path)
    first = _run_gate_cli(_auth_args(bundle))
    assert first.returncode == 0
    first_payload = json.loads(first.stdout)
    assert first_payload['status'] == 'review_only'
    assert first_payload['artifacts_verified'] is True
    assert first_payload['nonce_consumed'] is True
    assert first_payload['production_ready'] is False
    assert first_payload['publication_authorized'] is False

    replay = _run_gate_cli(_auth_args(bundle))
    assert replay.returncode == 1
    replay_payload = json.loads(replay.stdout)
    assert replay_payload['status'] == 'blocked'
    assert 'nonce_already_consumed' in replay_payload['errors']
    assert replay_payload['production_ready'] is False
    assert replay_payload['publication_authorized'] is False


def test_cli_rejects_world_readable_trust_file(tmp_path):
    bundle = _write_auth_bundle(tmp_path)
    os.chmod(bundle['trust'], 0o644)
    proc = _run_gate_cli(_auth_args(bundle))
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload['status'] == 'blocked'
    assert payload['production_ready'] is False
    assert payload['publication_authorized'] is False


def test_cli_rejects_tampered_and_symlink_artifact(tmp_path):
    bundle = _write_auth_bundle(tmp_path)
    target = bundle['artifacts_dir'] / f'{REQUIRED[0]}.json'
    target.write_bytes(target.read_bytes() + b' ')
    tampered = _run_gate_cli(_auth_args(bundle))
    assert tampered.returncode == 1
    assert json.loads(tampered.stdout)['status'] == 'blocked'

    real_copy = tmp_path / 'real.json'
    real_copy.write_bytes(b'{}')
    target.unlink()
    target.symlink_to(real_copy)
    symlinked = _run_gate_cli(_auth_args(bundle))
    assert symlinked.returncode == 1
    assert json.loads(symlinked.stdout)['status'] == 'blocked'


def test_cli_rejects_mixed_or_incomplete_args(tmp_path):
    report_path = tmp_path / 'report.json'
    report_path.write_text('{"checks": {}}', encoding='utf-8')
    mixed = _run_gate_cli(['--report', str(report_path), '--manifest', str(report_path)])
    assert mixed.returncode == 2

    bundle = _write_auth_bundle(tmp_path)
    incomplete_args = _auth_args(bundle)
    db_idx = incomplete_args.index('--db')
    del incomplete_args[db_idx:db_idx + 2]
    incomplete = _run_gate_cli(incomplete_args)
    assert incomplete.returncode == 2
