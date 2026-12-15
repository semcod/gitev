"""Inventory installed Python distributions; never authorize a release."""
import argparse
import importlib.metadata as md
import json
from pathlib import Path
from urllib.parse import quote
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from dependency_audit import audit


def inventory(distributions):
    components, findings, requirements = {}, [], {}
    for dist in distributions:
        raw_name = dist.metadata.get('Name') if hasattr(dist.metadata, 'get') else dist.metadata['Name']
        if not isinstance(raw_name, str) or not raw_name.strip():
            findings.append({'package': '<missing>', 'reason': 'missing_name'})
            continue
        name = canonicalize_name(raw_name)
        version = dist.version
        ref = 'pkg:pypi/' + quote(name, safe='') + '@' + quote(version, safe='')
        if name in components:
            findings.append({'package': name, 'reason': 'duplicate_distribution'})
            continue
        components[name] = {'type': 'library', 'name': name, 'version': version, 'purl': ref, 'bom-ref': ref}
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
    return {'schema': 'gitev.python-supply.v1', 'sbom': {'bomFormat': 'CycloneDX', 'specVersion': '1.5', 'version': 1, 'components': sorted(components.values(), key=lambda c: c['name']), 'dependencies': edges}, 'findings': findings, 'status': 'blocked', 'vulnerability_verified': False, 'artifact_verified': False, 'license_verified': False, 'production_ready': False}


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
