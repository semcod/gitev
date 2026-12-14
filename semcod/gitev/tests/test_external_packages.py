import json
from email.message import Message
from types import SimpleNamespace
import pytest
from gitev.external_packages import discover, pypi


def test_installed():
    m = Message(); m['Name'] = 'Example_Pkg'; m['Summary'] = 'Parser'; m['Requires-Dist'] = 'other>=1'
    r = discover('parser', distributions=[SimpleNamespace(metadata=m, version='1')])
    assert r['candidates'][0]['name'] == 'example-pkg'
    assert not r['execution_authorized']


def test_pypi():
    data = {'info': {'name':'Example-Pkg','version':'2','license_expression':'MIT'}, 'urls': []}
    r = discover('parser', ['Example_Pkg'], True, [], lambda url: json.dumps(data).encode())
    assert r['candidates'][0]['license_expression'] == 'MIT'
    assert not r['license_verified']


def test_rejections():
    with pytest.raises(ValueError): discover('x', ['x'], distributions=[])
    with pytest.raises(ValueError): pypi('../x')
    with pytest.raises(ValueError): pypi('x', lambda _: b'x'*4_000_001)
    with pytest.raises(ValueError): pypi('x', lambda _: b'{"info":{"name":"y"}}')
