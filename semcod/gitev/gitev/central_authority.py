"""Fixed local broker client for the isolated deployment profile."""
import pwd
from pathlib import Path
from .authorization_broker import request_grant
from .execution_authorization import binding
from .sandbox_transaction import exclusive

SOCKET = '/run/gitev-auth/broker.sock'
STATE = Path('/var/lib/gitev/executor')


def execute_central(plan, projects, out, image, suite, roots, *, policy, envelope, engine='podman', **kwargs):
    from .recipe_execute import execute
    import os
    if os.getuid() != pwd.getpwnam('gitev-executor').pw_uid:
        raise ValueError('executor identity required')
    if engine != 'podman':
        raise ValueError('central profile requires podman')
    for path in [*projects.values(), suite, out]:
        p = Path(path).resolve()
        if p.is_relative_to(STATE) or STATE.is_relative_to(p):
            raise ValueError('executor state overlap')
    with exclusive(projects, STATE/'locks'):
        expected = binding(plan, projects, policy, image, suite, roots, engine)
        request_grant(SOCKET, envelope, expected, pwd.getpwnam('gitev-operator').pw_uid)
        def recheck():
            if binding(plan, projects, policy, image, suite, roots, engine) != expected:
                raise ValueError('authorized input drift')
        recheck()
        return execute(plan, projects, out, image, suite, roots, local_policy=policy, engine=engine, authorization_check=recheck, **kwargs)
