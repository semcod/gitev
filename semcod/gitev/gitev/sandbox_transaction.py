"""Cooperative local transaction locks; not an OS sandbox."""
import fcntl
import os
import stat
from contextlib import contextmanager, ExitStack
from pathlib import Path
from .execution_authorization import binding, authorize

@contextmanager
def exclusive(projects, directory):
    directory = Path(directory).resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise ValueError('private lock directory required')
    import hashlib
    with ExitStack() as stack:
        for path in sorted({str(Path(p).resolve(strict=True)) for p in projects.values()}):
            name = hashlib.sha256(path.encode()).hexdigest()+'.lock'
            fd = os.open(directory/name, os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW, 0o600)
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
                raise ValueError('invalid lock file')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError('project transaction busy') from exc
        yield

def execute_granted(plan, projects, out, image, suite, roots, *, policy, envelope, trust, state, engine='docker', **kwargs):
    from .recipe_execute import execute
    state = Path(state).resolve()
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError('private authorization state required')
    if any(state.is_relative_to(Path(p).resolve()) or Path(p).resolve().is_relative_to(state) for p in projects.values()):
        raise ValueError('authorization state overlaps project')
    for protected in (Path(suite).resolve(), Path(out).resolve()):
        if state.is_relative_to(protected) or protected.is_relative_to(state):
            raise ValueError('authorization state overlaps suite or output')
    ledger = state/'grants.sqlite'
    for entry in (ledger, *(state / ('grants.sqlite' + suffix) for suffix in ('-wal', '-shm', '-journal'))):
        if entry.exists() or entry.is_symlink():
            info = entry.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1 or info.st_mode & 0o077:
                raise ValueError('invalid authorization ledger')
    fd = os.open(ledger, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1 or info.st_mode & 0o077:
            raise ValueError('invalid authorization ledger')
    finally:
        os.close(fd)
    with exclusive(projects, state/'locks'):
        expected = binding(plan, projects, policy, image, suite, roots, engine)
        authorize(envelope, trust, state/'grants.sqlite', expected)
        def recheck():
            if binding(plan, projects, policy, image, suite, roots, engine) != expected:
                raise ValueError('authorized input drift')
        return execute(plan, projects, out, image, suite, roots, local_policy=policy, engine=engine, authorization_check=recheck, **kwargs)
