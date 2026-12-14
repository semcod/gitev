"""Read-only qualification of a pinned PyPI artifact; never installs code."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from packaging.specifiers import SpecifierSet
from packaging.version import Version
from .external_packages import normalize


def osv_query(name, version):
    req = Request('https://api.osv.dev/v1/query', data=json.dumps({'package': {'ecosystem': 'PyPI', 'name': name}, 'version': version}).encode(), headers={'Content-Type': 'application/json'})
    with urlopen(req, timeout=15) as response:
        raw = response.read(4000001)
    if len(raw) > 4000000:
        raise ValueError('OSV response too large')
    return json.loads(raw)


def qualify(candidate, artifact, python_version, allowed_licenses, online=False, query=osv_query):
    name = normalize(candidate['name'])
    version = str(Version(candidate['version']))
    path = Path(artifact)
    matches = [a for a in candidate.get('artifacts', []) if a['filename'] == path.name]
    with path.open('rb') as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
        digest = h.hexdigest()
    integrity = len(matches) == 1 and matches[0].get('sha256') == digest and matches[0].get('yanked') is False
    license_ok = candidate.get('license_expression') in allowed_licenses and bool(candidate.get('license_expression'))
    spec = candidate.get('requires_python')
    python_ok = bool(spec) and Version(python_version) in SpecifierSet(spec)
    vulnerabilities = None
    if online:
        try:
            result = query(name, version)
            if isinstance(result, dict) and set(result) <= {'vulns'} and isinstance(result.get('vulns', []), list):
                vulnerabilities = [v['id'] for v in result.get('vulns', []) if isinstance(v, dict) and isinstance(v.get('id'), str)]
                if len(vulnerabilities) != len(result.get('vulns', [])):
                    vulnerabilities = None
        except (OSError, ValueError, TypeError, KeyError):
            pass
    checks = dict(artifact_matches_metadata=integrity, declared_license_allowed=license_ok, python_compatible=python_ok, osv_no_known_findings=vulnerabilities == [])
    return dict(schema='gitev.package-qualification.v1', name=name, version=version, sha256=digest, checks=checks, vulnerabilities=vulnerabilities, status='review_only' if all(checks.values()) else 'blocked', dependencies=candidate.get('requires', []), transitive_verified=False, license_verified=False, execution_authorized=False, publication_authorized=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', required=True)
    p.add_argument('--artifact', required=True)
    p.add_argument('--python-version', required=True)
    p.add_argument('--allow-license', action='append', default=[])
    p.add_argument('--online', action='store_true')
    a = p.parse_args()
    print(json.dumps(qualify(json.loads(Path(a.candidate).read_text()), a.artifact, a.python_version, a.allow_license, a.online), indent=2))

if __name__ == '__main__':
    main()
