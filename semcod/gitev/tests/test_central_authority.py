import os
from types import SimpleNamespace
import pytest
from gitev import central_authority as c


def test_wrong_identity(monkeypatch):
    monkeypatch.setattr(c.pwd, 'getpwnam', lambda _: SimpleNamespace(pw_uid=os.getuid()+1))
    with pytest.raises(ValueError, match='identity'):
        c.execute_central({}, {}, '/tmp/out', 'image', '/tmp/suite', {}, policy={}, envelope={})


def test_wrong_engine(monkeypatch):
    monkeypatch.setattr(c.pwd, 'getpwnam', lambda _: SimpleNamespace(pw_uid=os.getuid()))
    with pytest.raises(ValueError, match='podman'):
        c.execute_central({}, {}, '/tmp/out', 'image', '/tmp/suite', {}, policy={}, envelope={}, engine='docker')
