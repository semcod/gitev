"""Read declared requirements without installing or importing project code."""
import json
import pathlib
import tomllib


def audit(root):
    projects = {}
    for name in ('uriops', 'gitev'):
        data = tomllib.loads((root / 'semcod' / name / 'pyproject.toml').read_text())
        p = data['project']
        projects[name] = {k: p.get(k, []) for k in ('version', 'requires-python', 'dependencies', 'optional-dependencies')}
        projects[name]['build_requires'] = data['build-system']['requires']
    return {'projects': projects, 'workspace_python_minimum': '3.11', 'dependency_resolution_verified': False, 'vulnerability_verified': False, 'production_ready': False}


if __name__ == '__main__':
    print(json.dumps(audit(pathlib.Path(__file__).resolve().parents[1]), indent=2))
