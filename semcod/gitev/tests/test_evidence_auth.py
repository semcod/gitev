import pytest
from gitev.evidence_auth import assess
from gitev.mesh_auth import sign
from gitev.release_gate import REQUIRED

KEY = b'x'*32
C = dict(transaction='tx1', source_sha256='a'*64, registry_epoch='b'*64, nonce='c'*64)

def envelope(check='gitev', **changes):
    return sign(dict(C, check=check, status='PASS', artifact_sha256='d'*64) | changes, KEY, 'sensor', 'release-review', 'qualification', 100)

def run(items, **kwargs):
    return assess(items, {'sensor': KEY}, {'sensor': REQUIRED}, C, now=kwargs.get('now', 101))

def test_complete():
    r=run([envelope(k) for k in REQUIRED]); assert r['authenticated_complete'] and not r['production_ready']

@pytest.mark.parametrize('change',[{'nonce':'e'*64},{'registry_epoch':'e'*64},{'status':'FAIL'},{'artifact_sha256':'bad'},{'check':'unknown'}])
def test_invalid(change):
    e=envelope(); e['payload'].update(change); assert run([e])['errors']

def test_signed_wrong_context():
    assert run([envelope(nonce='e'*64)])['errors']

def test_duplicate_and_expiry():
    assert run([envelope(),envelope()])['errors']; assert run([envelope()],now=500)['errors']

def test_scope():
    assert assess([envelope()], {'sensor':KEY}, {'sensor':[]}, C, now=101)['errors']
