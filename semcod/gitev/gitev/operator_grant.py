"""Explicit local operator grant issuance; no execution or publication."""
import argparse
import json
import os
import re
import secrets
from pathlib import Path
from .execution_authorization import binding
from .mesh_auth import sign


def write_new(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def issue(config, plan, policy, suite, roots, image, trust_file, operator, out):
    root = Path(config['root']).resolve(strict=True)
    paths = [Path(config[k]).resolve(strict=True) for k in ('source', 'target')]
    projects = {p.relative_to(root).as_posix(): str(p) for p in paths}
    if len(projects) != 2 or any(not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+', k) for k in projects):
        raise ValueError('invalid project scope')
    if set(roots) != set(projects) or config['engine'] not in ('docker', 'podman'):
        raise ValueError('invalid roots or engine')
    if not re.fullmatch(r'[^\s,]+@sha256:[0-9a-f]{64}', image) or image.startswith('-'):
        raise ValueError('digest-pinned image required')
    import stat
    fd = os.open(trust_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd) as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError('private trust file required')
        key = bytes.fromhex(json.loads(f.read(65537))[operator])
    digest = binding(plan, projects, policy, image, suite, roots, config['engine'])
    envelope = sign({'binding': digest, 'nonce': secrets.token_hex(32)}, key, operator, 'recipe-executor', 'execution-grant')
    write_new(out, envelope)
    return {'binding': digest, 'grant': str(out), 'publication_authorized': False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init-key')
    init.add_argument('--trust-file', required=True)
    init.add_argument('--operator', required=True)
    grant = sub.add_parser('issue')
    for name in ('config','plan','policy','suite','roots','image','trust-file','operator','out'):
        grant.add_argument('--'+name, required=True)
    grant.add_argument('--approve', action='store_true', required=True)
    a = p.parse_args(argv)
    try:
        if a.command == 'init-key':
            write_new(a.trust_file, {a.operator: secrets.token_hex(32)})
            result = {'trust_file': a.trust_file}
        else:
            load = lambda path: json.loads(Path(path).read_text())
            result = issue(load(a.config), load(a.plan), load(a.policy), a.suite, load(a.roots), a.image, a.trust_file, a.operator, a.out)
        print(json.dumps(result)); return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc)})); return 2

if __name__ == '__main__':
    raise SystemExit(main())
