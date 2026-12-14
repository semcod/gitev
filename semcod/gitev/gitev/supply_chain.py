"""Offline inventory and conservative review gate for npm lockfile v2/v3."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import quote


def inventory(lock, allowed=()):
    if lock.get('lockfileVersion') not in (2, 3) or not isinstance(lock.get('packages'), dict):
        raise ValueError('npm lockfile v2/v3 required')
    packages = lock['packages']
    components, findings = [], []
    for path, meta in sorted(packages.items()):
        if not path:
            continue
        name = path.rsplit('node_modules/', 1)[-1]
        version = meta.get('version')
        if not path.startswith('node_modules/') or meta.get('link') or not isinstance(version, str) or not version:
            findings.append({'path': path, 'reason': 'unsupported_entry'})
            continue
        ref = path
        component = {'type': 'library', 'bom-ref': ref, 'name': name, 'version': version,
                     'purl': 'pkg:npm/' + quote(name, safe='/') + '@' + quote(version, safe='')}
        components.append(component)
        if meta.get('license') not in allowed or not meta.get('license'):
            findings.append({'path': path, 'reason': 'license_unknown_or_disallowed'})
        if not meta.get('integrity'):
            findings.append({'path': path, 'reason': 'missing_integrity_metadata'})
    refs = {c['bom-ref'] for c in components}
    edges = []
    for path in sorted(refs):
        deps = []
        for name in sorted(packages[path].get('dependencies', {})):
            parent = path
            while True:
                candidate = (parent + '/' if parent else '') + 'node_modules/' + name
                if candidate in refs:
                    deps.append(candidate)
                    break
                if not parent:
                    findings.append({'path': path, 'reason': 'unresolved_dependency', 'name': name})
                    break
                parent = parent.rsplit('/node_modules/', 1)[0] if '/node_modules/' in parent else ''
        edges.append({'ref': path, 'dependsOn': sorted(set(deps))})
    return {'schema': 'gitev.supply-chain.v1', 'lock_sha256': hashlib.sha256(json.dumps(lock, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), 'sbom': {'bomFormat': 'CycloneDX', 'specVersion': '1.5', 'version': 1, 'components': components, 'dependencies': edges}, 'findings': findings, 'status': 'blocked' if findings else 'review_only', 'transitive_verified': False, 'vulnerability_verified': False, 'artifact_verified': False, 'execution_authorized': False, 'publication_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lock', required=True)
    p.add_argument('--allow-license', action='append', default=[])
    a = p.parse_args()
    print(json.dumps(inventory(json.loads(Path(a.lock).read_text()), a.allow_license), indent=2))

if __name__ == '__main__':
    main()
