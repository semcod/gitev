"""Load operator credentials from a private local file, never CLI secrets."""
import json
import os
import stat
from pathlib import Path


def load_credentials(grant, trust_file, state):
    if not all((grant, trust_file, state)):
        raise ValueError('grant, trust-file and secure-state required')
    fd = os.open(trust_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'r') as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
            raise ValueError('private trust file required')
        raw = json.loads(f.read(65537))
    if not isinstance(raw, dict) or not raw:
        raise ValueError('invalid trust registry')
    trust = {k: bytes.fromhex(v) for k,v in raw.items()}
    if any(len(v)<32 for v in trust.values()):
        raise ValueError('invalid trust key')
    return dict(envelope=json.loads(Path(grant).read_text()), trust=trust, state=state)
