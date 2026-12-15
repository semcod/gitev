"""Local explicit allowlist; not a production Policy DSL authority."""
from pathlib import PurePosixPath
from .fingerprints import digest_json_strict

class LocalPolicy:
    def __init__(self, policy, plan, projects):
        if set(policy) not in ({'plan_sha256','projects','operations'}, {'plan_sha256','projects','operations','model_profile'}):
            raise ValueError('invalid local policy')
        if policy['plan_sha256'] != digest_json_strict(plan):
            raise ValueError('policy plan mismatch')
        if not isinstance(policy['projects'], list) or set(policy['projects']) != set(projects):
            raise ValueError('policy project mismatch')
        if not isinstance(policy['operations'], list) or not all(isinstance(x,str) for x in policy['operations']):
            raise ValueError('invalid operations')
        from .model_authorization import validate_profile
        validate_profile(policy, plan['steps'], 11434)
        self.model_profile = dict(policy['model_profile']) if 'model_profile' in policy else None
        self.projects = frozenset(projects)
        self.operations = frozenset(policy['operations'])
        for step in plan['steps']:
            self.check(step)

    def check(self, step):
        if step['operation'] not in self.operations:
            raise ValueError('operation denied by local policy')
        args = step['arguments']
        for key in ('project','target_project'):
            if key in args and args[key] not in self.projects:
                raise ValueError('project denied by local policy')
        for key in ('source','target'):
            if key in args:
                p = PurePosixPath(args[key])
                if p.is_absolute() or '..' in p.parts or '/'.join(p.parts[:2]) not in self.projects:
                    raise ValueError('path denied by local policy')
