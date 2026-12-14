import subprocess
from types import SimpleNamespace
import pytest
from gitev.container_runtime import execute, probe


def test_timeout_cleanup():
    calls=[]
    def runner(cmd, **kw):
        calls.append(cmd)
        if cmd[1]=='run': raise subprocess.TimeoutExpired(cmd, 1)
        return SimpleNamespace(returncode=0)
    with pytest.raises(subprocess.TimeoutExpired):
        execute(['docker','run','image'], engine='podman', runner=runner, timeout=1)
    assert calls[1]==['podman','rm','-f',calls[0][3]]


def test_cleanup_failure():
    def runner(cmd, **kw):
        if cmd[1]=='run': raise subprocess.TimeoutExpired(cmd, 1)
        raise subprocess.CalledProcessError(1,cmd)
    with pytest.raises(RuntimeError, match='cleanup unconfirmed'):
        execute(['docker','run','image'],runner=runner)


def test_probe_missing(monkeypatch):
    monkeypatch.setattr('shutil.which',lambda _:None)
    assert probe()['reason']=='cli_missing'
