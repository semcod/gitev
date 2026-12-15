import base64
import hashlib
import importlib.metadata as md
import json
from types import SimpleNamespace
import subprocess
import sys
from pathlib import Path
from python_supply import inventory

ROOT = Path(__file__).resolve().parents[1]


class _FakeEntry:
    def __init__(self, rel, target, hash_obj, size):
        self._rel = rel
        self._target = target
        self.hash = hash_obj
        self.size = size

    def locate(self):
        return self._target

    def __str__(self):
        return self._rel


def dist(name, version, requires=(), *, metadata_extra=None, files=None):
    meta = {'Name': name, **(metadata_extra or {})}
    return SimpleNamespace(metadata=meta, version=version, requires=requires, files=files)


def _sha256_entry(tmp_path, name, content, *, mode='sha256', override_digest=None, override_size=None, symlink=False):
    path = tmp_path / name
    path.write_bytes(content)
    if symlink:
        link = tmp_path / ('link_' + name)
        link.symlink_to(path)
        target = link
    else:
        target = path
    digest = override_digest or base64.urlsafe_b64encode(hashlib.sha256(content).digest()).rstrip(b'=').decode('ascii')
    size = len(content) if override_size is None else override_size
    return _FakeEntry(name, target, md.FileHash(f'{mode}={digest}'), size)


def test_edges():
    r = inventory([dist('A', '1', ['B>=2']), dist('B', '2')])
    assert r['sbom']['dependencies'][0]['dependsOn'] == ['pkg:pypi/b@2']
    assert not r['findings'] and not r['production_ready']


def test_missing():
    assert inventory([dist('A', '1', ['B>=2'])])['findings']


def test_duplicate():
    assert inventory([dist('A_B', '1'), dist('a-b', '2')])['findings']


def test_marker():
    assert not inventory([dist('A', '1', ['B; extra == "test"'])])['findings']


def test_missing_name():
    r = inventory([SimpleNamespace(metadata={}, version='1.0', requires=())])
    assert r['findings'] == [{'package': '<missing>', 'reason': 'missing_name'}]


def test_spdx_license_expression_and_classifier():
    r = inventory([
        dist('expr-pkg', '1.0', metadata_extra={'License-Expression': 'Apache-2.0 OR BSD-2-Clause'}),
        dist('cls-pkg', '1.0', metadata_extra={'Classifier': ['License :: OSI Approved :: MIT License']}),
        dist('bad-pkg', '1.0', metadata_extra={'License-Expression': 'MIT OR'}),
        dist('none-pkg', '1.0'),
    ])
    by_name = {c['name']: c for c in r['sbom']['components']}
    assert by_name['expr-pkg']['licenses'] == [{'expression': 'Apache-2.0 OR BSD-2-Clause'}]
    assert by_name['cls-pkg']['licenses'] == [{'expression': 'MIT'}]
    assert 'licenses' not in by_name['bad-pkg']
    assert 'licenses' not in by_name['none-pkg']
    assert r['license_verified'] is False
    assert r['license_findings'] == [
        {'package': 'bad-pkg', 'reason': 'missing_or_unknown_license'},
        {'package': 'none-pkg', 'reason': 'missing_or_unknown_license'},
    ]


def test_record_integrity_pass_and_tamper_detection(tmp_path):
    valid_entry = _sha256_entry(tmp_path, 'ok.py', b'print(1)\n')
    ok = inventory([
        dist('ok-pkg', '1.0', metadata_extra={'License-Expression': 'MIT'}, files=[valid_entry])
    ])
    assert ok['artifact_verified'] is True
    assert ok['license_verified'] is True
    assert ok['verified_file_count'] == 1
    assert ok['artifact_findings'] == []
    assert ok['license_findings'] == []
    assert ok['vulnerability_verified'] is False
    assert ok['status'] == 'blocked'
    assert ok['production_ready'] is False

    tampered_entry = _sha256_entry(tmp_path, 'bad.py', b'print(1)\n', override_digest='A' * 43)
    tampered = inventory([
        dist('bad-pkg', '1.0', metadata_extra={'License-Expression': 'MIT'}, files=[tampered_entry])
    ])
    assert tampered['artifact_verified'] is False
    assert tampered['artifact_findings'][0]['reason'] == 'digest_mismatch'

    sized_entry = _sha256_entry(tmp_path, 'sz.py', b'print(1)\n', override_size=999)
    sized = inventory([
        dist('sz-pkg', '1.0', metadata_extra={'License-Expression': 'MIT'}, files=[sized_entry])
    ])
    assert sized['artifact_verified'] is False
    assert sized['artifact_findings'][0]['reason'] == 'size_mismatch'

    md5_entry = _sha256_entry(tmp_path, 'md5.py', b'print(1)\n', mode='md5', override_digest='0' * 32)
    md5_res = inventory([
        dist('md5-pkg', '1.0', metadata_extra={'License-Expression': 'MIT'}, files=[md5_entry])
    ])
    assert md5_res['artifact_verified'] is False
    assert md5_res['artifact_findings'][0]['reason'] == 'unsupported_hash_algorithm'

    sym_entry = _sha256_entry(tmp_path, 'sym.py', b'print(1)\n', symlink=True)
    sym_res = inventory([
        dist('sym-pkg', '1.0', metadata_extra={'License-Expression': 'MIT'}, files=[sym_entry])
    ])
    assert sym_res['artifact_verified'] is False
    assert sym_res['artifact_findings'][0]['reason'] == 'missing_or_non_regular_file'


def test_cli_creates_parent_and_exits_one(tmp_path):
    out = tmp_path / 'nested' / 'supply.json'
    proc = subprocess.run([sys.executable, str(ROOT / 'scripts/python_supply.py'), '--out', str(out)], capture_output=True, text=True)
    assert proc.returncode == 1 and out.is_file()


def test_cli_report_includes_supply_verification_fields(tmp_path):
    out = tmp_path / 'supply-report.json'
    proc = subprocess.run([sys.executable, str(ROOT / 'scripts/python_supply.py'), '--out', str(out)], capture_output=True, text=True)
    assert proc.returncode == 1
    payload = json.loads(out.read_text(encoding='utf-8'))
    assert isinstance(payload['license_findings'], list)
    assert isinstance(payload['artifact_findings'], list)
    assert isinstance(payload['verified_file_count'], int) and payload['verified_file_count'] >= 0
    assert payload['vulnerability_verified'] is False
    assert payload['status'] == 'blocked'
    assert payload['production_ready'] is False
