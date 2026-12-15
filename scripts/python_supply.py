"""Inventory installed Python distributions; never authorize a release."""
import argparse
import base64
import hashlib
import hmac
import importlib.metadata as md
import json
import os
import re
import stat
from pathlib import Path
from urllib.parse import quote
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from dependency_audit import audit

_SPDX_ID_RE = re.compile(r'^[A-Za-z0-9.+-]+$')
_SPDX_FORBIDDEN = {'NONE', 'NOASSERTION', 'UNKNOWN'}
_CLASSIFIER_SPDX = (
    ('License :: OSI Approved :: MIT License', 'MIT'),
    ('License :: OSI Approved :: Apache Software License', 'Apache-2.0'),
    ('License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)', 'MPL-2.0'),
    ('License :: OSI Approved :: ISC License (ISCL)', 'ISC'),
    ('License :: OSI Approved :: Python Software Foundation License', 'PSF-2.0'),
    ('License :: OSI Approved :: Zero-Clause BSD (0BSD)', '0BSD'),
    ('License :: Public Domain :: The Unlicense (Unlicense)', 'Unlicense'),
    ('License :: OSI Approved :: The Unlicense (Unlicense)', 'Unlicense'),
    ('BSD 2-Clause', 'BSD-2-Clause'),
    ('BSD 3-Clause', 'BSD-3-Clause'),
)
_LICENSE_ALIASES = {
    'MIT': 'MIT',
    'Apache-2.0': 'Apache-2.0',
    'Apache 2.0': 'Apache-2.0',
    'BSD-2-Clause': 'BSD-2-Clause',
    'BSD-3-Clause': 'BSD-3-Clause',
    'ISC': 'ISC',
    'MPL-2.0': 'MPL-2.0',
    'PSF-2.0': 'PSF-2.0',
    'MIT-CMU': 'MIT-CMU',
}


def _meta_get(metadata, key):
    return metadata.get(key) if hasattr(metadata, 'get') else metadata[key]


def _meta_get_all(metadata, key):
    if hasattr(metadata, 'get_all'):
        return metadata.get_all(key) or []
    value = metadata.get(key) if isinstance(metadata, dict) else None
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _valid_spdx_expression(expr):
    if not isinstance(expr, str) or not expr.strip():
        return None
    spaced = expr.replace('(', ' ( ').replace(')', ' ) ')
    tokens = spaced.split()
    if not tokens:
        return None
    depth = 0
    expect_operand = True
    expect_exception = False
    for token in tokens:
        if token == '(':
            if not expect_operand or expect_exception:
                return None
            depth += 1
        elif token == ')':
            if expect_operand or expect_exception or depth == 0:
                return None
            depth -= 1
        elif token in ('AND', 'OR'):
            if expect_operand or expect_exception:
                return None
            expect_operand = True
        elif token == 'WITH':
            if expect_operand or expect_exception:
                return None
            expect_operand = True
            expect_exception = True
        else:
            if not expect_operand or not _SPDX_ID_RE.fullmatch(token) or token.upper() in _SPDX_FORBIDDEN:
                return None
            expect_operand = False
            expect_exception = False
    if depth != 0 or expect_operand or expect_exception:
        return None
    normalized = ' '.join(tokens).replace('( ', '(').replace(' )', ')')
    return normalized


def _extract_spdx(metadata):
    expr = _valid_spdx_expression(_meta_get(metadata, 'License-Expression'))
    if expr:
        return expr

    classifiers = _meta_get_all(metadata, 'Classifier')
    matched = []
    for raw in classifiers:
        if not isinstance(raw, str) or not raw.startswith('License ::'):
            continue
        for needle, spdx_id in _CLASSIFIER_SPDX:
            if raw == needle or needle in raw:
                if spdx_id not in matched:
                    matched.append(spdx_id)
                break
    if matched:
        return ' AND '.join(sorted(matched))

    raw_license = _meta_get(metadata, 'License')
    if isinstance(raw_license, str):
        stripped = raw_license.strip()
        if stripped and '\n' not in stripped and stripped in _LICENSE_ALIASES:
            return _LICENSE_ALIASES[stripped]
    return None


def _verify_distribution_artifacts(dist, name, artifact_findings):
    files = getattr(dist, 'files', None)
    if files is None:
        artifact_findings.append({'package': name, 'reason': 'missing_record'})
        return 0
    verified = 0
    hashed_seen = 0
    for entry in files:
        file_hash = getattr(entry, 'hash', None)
        if file_hash is None:
            continue
        hashed_seen += 1
        if getattr(file_hash, 'mode', None) != 'sha256':
            artifact_findings.append({
                'package': name,
                'file': str(entry),
                'reason': 'unsupported_hash_algorithm',
                'algorithm': getattr(file_hash, 'mode', None),
            })
            continue
        try:
            target = Path(entry.locate())
            fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, 'rb') as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise OSError('non-regular file')
                data = stream.read()
        except OSError:
            artifact_findings.append({
                'package': name,
                'file': str(entry),
                'reason': 'missing_or_non_regular_file',
            })
            continue
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode('ascii')
        expected = getattr(file_hash, 'value', '') or ''
        if not hmac.compare_digest(digest, expected):
            artifact_findings.append({'package': name, 'file': str(entry), 'reason': 'digest_mismatch'})
            continue
        expected_size = getattr(entry, 'size', None)
        if expected_size is not None and len(data) != expected_size:
            artifact_findings.append({'package': name, 'file': str(entry), 'reason': 'size_mismatch'})
            continue
        verified += 1
    if hashed_seen == 0:
        artifact_findings.append({'package': name, 'reason': 'no_hashed_files'})
    return verified


def inventory(distributions):
    components, findings, requirements = {}, [], {}
    license_findings, artifact_findings = [], []
    verified_file_count = 0
    for dist in distributions:
        raw_name = _meta_get(dist.metadata, 'Name')
        if not isinstance(raw_name, str) or not raw_name.strip():
            findings.append({'package': '<missing>', 'reason': 'missing_name'})
            continue
        name = canonicalize_name(raw_name)
        version = dist.version
        ref = 'pkg:pypi/' + quote(name, safe='') + '@' + quote(version, safe='')
        if name in components:
            findings.append({'package': name, 'reason': 'duplicate_distribution'})
            continue
        component = {'type': 'library', 'name': name, 'version': version, 'purl': ref, 'bom-ref': ref}
        spdx = _extract_spdx(dist.metadata)
        if spdx:
            component['licenses'] = [{'expression': spdx}]
        else:
            license_findings.append({'package': name, 'reason': 'missing_or_unknown_license'})
        verified_file_count += _verify_distribution_artifacts(dist, name, artifact_findings)
        components[name] = component
        requirements[name] = dist.requires or []
    edges = []
    for name, reqs in sorted(requirements.items()):
        deps = set()
        for raw in reqs:
            try:
                req = Requirement(raw)
                if req.marker and not req.marker.evaluate({'extra': ''}):
                    continue
                target = components.get(canonicalize_name(req.name))
                if target is None or not req.specifier.contains(target['version'], prereleases=True):
                    findings.append({'package': name, 'requirement': raw, 'reason': 'missing_or_incompatible'})
                else:
                    deps.add(target['bom-ref'])
            except ValueError:
                findings.append({'package': name, 'reason': 'invalid_requirement'})
        edges.append({'ref': components[name]['bom-ref'], 'dependsOn': sorted(deps)})
    return {
        'schema': 'gitev.python-supply.v1',
        'sbom': {
            'bomFormat': 'CycloneDX',
            'specVersion': '1.5',
            'version': 1,
            'components': sorted(components.values(), key=lambda c: c['name']),
            'dependencies': edges,
        },
        'findings': findings,
        'license_findings': license_findings,
        'artifact_findings': artifact_findings,
        'verified_file_count': verified_file_count,
        'status': 'blocked',
        'vulnerability_verified': False,
        'artifact_verified': bool(components) and not findings and not artifact_findings and verified_file_count > 0,
        'license_verified': bool(components) and not findings and not license_findings,
        'production_ready': False,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    report = inventory(md.distributions())
    report['declared'] = audit(Path(__file__).resolve().parents[1])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x') as f:
        json.dump(report, f, indent=2)
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
