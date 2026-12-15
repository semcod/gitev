"""Read-only qualification of provisioned Linux identities and private state."""
import argparse
import json
import os
import pwd
import stat
from pathlib import Path

ROLES = ('operator', 'executor', 'model', 'sensor')

def assess(base=Path('/var/lib/gitev'), lookup=pwd.getpwnam):
    checks = {}
    identities = {}
    for role in ROLES:
        try:
            identities[role] = lookup('gitev-' + role).pw_uid
        except KeyError:
            pass
    checks['distinct_nonroot_uids'] = len(identities) == 4 and len(set(identities.values())) == 4 and 0 not in identities.values()
    for role in ROLES:
        path = base / role
        try:
            s = path.lstat()
            checks[role + '_private_state'] = stat.S_ISDIR(s.st_mode) and s.st_uid == identities.get(role) and stat.S_IMODE(s.st_mode) == 0o700
        except OSError:
            checks[role + '_private_state'] = False
    try:
        s = base.lstat()
        checks['root_owned_parent'] = stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022
    except OSError:
        checks['root_owned_parent'] = False
    return {'schema':'gitev.isolation-preflight.v1','checks':checks,'status':'review_only' if all(checks.values()) else 'blocked','production_ready':False,'publication_authorized':False,'native_service_isolation_verified':False}

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--base', type=Path, default=Path('/var/lib/gitev'))
    args = p.parse_args()
    report = assess(args.base)
    print(json.dumps(report, indent=2))
    return 0 if report['status'] == 'review_only' else 1

if __name__ == '__main__':
    raise SystemExit(main())
