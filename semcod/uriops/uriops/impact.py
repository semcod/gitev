"""Conservative local Python distribution dependency impact, no imports executed."""
import re
import tomllib
from pathlib import Path
from collections import defaultdict
from .epoch import projects


def normalize(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def graph(root):
    providers = defaultdict(set)
    requirements = {}
    unknown = []
    for org, repo in projects(root):
        key = f'{org.name}/{repo.name}'
        path = repo / 'pyproject.toml'
        if not path.is_file() or path.is_symlink():
            unknown.append(key)
            continue
        try:
            data = tomllib.loads(path.read_text())['project']
            providers[normalize(data['name'])].add(key)
            deps = list(data.get('dependencies', []))
            for group in data.get('optional-dependencies', {}).values():
                deps.extend(group)
            requirements[key] = set()
            for dep in deps:
                match = re.match(r'^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)', dep)
                if not match:
                    raise ValueError('invalid requirement')
                requirements[key].add(normalize(match[1]))
            if 'dependencies' in data.get('dynamic', []):
                unknown.append(key)
        except (ValueError, KeyError, TypeError, OSError):
            unknown.append(key)
    edges = sorted({(consumer, provider) for consumer, deps in requirements.items() for dep in deps for provider in providers.get(dep, ()) if consumer != provider})
    return {'edges': [list(e) for e in edges], 'unknown': sorted(set(unknown)), 'ambiguous': sorted(k for k,v in providers.items() if len(v)>1)}


def affected(previous, current, changed):
    reverse = defaultdict(set)
    for consumer, provider in previous.get('edges', []) + current.get('edges', []):
        reverse[provider].add(consumer)
    seen = set(changed)
    queue = list(seen)
    while queue:
        for consumer in reverse[queue.pop()]:
            if consumer not in seen:
                seen.add(consumer)
                queue.append(consumer)
    return {'projects': sorted(seen), 'unknown': sorted(set(previous.get('unknown', []) + current.get('unknown', []))), 'complete': False, 'execution_authorized': False}
