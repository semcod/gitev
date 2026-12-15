"""Linux local grant verification service; no execution or signing endpoint."""
import argparse
import json
import os
import socket
import stat
import struct
from pathlib import Path
from .execution_authorization import authorize

LIMIT = 65536


def receive(conn):
    with conn.makefile('rb') as stream:
        raw = stream.readline(LIMIT + 1)
    if len(raw) > LIMIT or not raw.endswith(b'\n'):
        raise ValueError('invalid frame')
    return json.loads(raw)


def send(conn, value):
    raw = json.dumps(value, allow_nan=False).encode() + b'\n'
    if len(raw) > LIMIT:
        raise ValueError('oversize frame')
    conn.sendall(raw)


def peer_uid(conn):
    return struct.unpack('3i', conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


def handle(conn, trust, db, allowed_uid):
    conn.settimeout(3)
    try:
        if peer_uid(conn) != allowed_uid:
            raise ValueError('peer denied')
        request = receive(conn)
        if set(request) != {'envelope', 'binding'}:
            raise ValueError('invalid request')
        binding = request['binding']
        if not isinstance(binding, str) or len(binding) != 64 or any(c not in '0123456789abcdef' for c in binding):
            raise ValueError('invalid binding')
        result = authorize(request['envelope'], trust, db, binding)
        send(conn, {'status': 'accepted', **result})
    except Exception:
        try:
            send(conn, {'status': 'blocked'})
        except OSError:
            pass


def request_grant(path, envelope, binding, broker_uid):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(5)
        conn.connect(str(path))
        if peer_uid(conn) != broker_uid:
            raise ValueError('unexpected broker identity')
        send(conn, {'envelope': envelope, 'binding': binding})
        result = receive(conn)
    if result != {'status': 'accepted', 'binding': binding, 'nonce_consumed': True, 'publication_authorized': False}:
        raise ValueError('broker denied grant')
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--socket', required=True)
    p.add_argument('--trust-file', required=True)
    p.add_argument('--state', required=True)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--allowed-uid', type=int)
    group.add_argument('--allowed-user')
    args = p.parse_args()
    if args.allowed_user:
        import pwd
        args.allowed_uid = pwd.getpwnam(args.allowed_user).pw_uid
    os.umask(0o077)
    state = Path(args.state)
    info = state.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('private state required')
    fd = os.open(args.trust_file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd) as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
            raise ValueError('private trust file required')
        trust = {k: bytes.fromhex(v) for k,v in json.loads(f.read(LIMIT)).items()}
    db = state / 'broker-grants.sqlite'
    for suffix in ('', '-wal', '-shm', '-journal'):
        path = Path(str(db) + suffix)
        if path.exists() or path.is_symlink():
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
                raise ValueError('unsafe ledger')
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(args.socket)
        os.chmod(args.socket, 0o666)  # peer UID is checked; use a restricted parent directory
        server.listen(8)
        try:
            while True:
                conn, _ = server.accept()
                with conn:
                    handle(conn, trust, db, args.allowed_uid)
        finally:
            os.unlink(args.socket)


if __name__ == '__main__':
    main()
