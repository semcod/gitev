import hashlib
import json
import pytest
from gitev.release_evidence import review_authenticated
from gitev.release_gate import REQUIRED
from gitev.mesh_auth import sign

@pytest.mark.parametrize('mode', ['valid','replay','manifest','failed','tampered','scope'])
def test_release_evidence(tmp_path, mode):
    manifest = b'{"schema":"gitev.release-manifest.v1","files":{"a":"digest"}}'
    digest = hashlib.sha256(manifest).hexdigest()
    challenge = dict(transaction='release', source_sha256=digest, registry_epoch='a'*64, nonce='b'*64)
    key = b'x'*32
    artifacts = {c: json.dumps(dict(check=c,status='PASS',manifest_sha256=digest,registry_epoch='a'*64)).encode() for c in REQUIRED}
    if mode == 'failed':
        artifacts[REQUIRED[0]] = artifacts[REQUIRED[0]].replace(b'PASS',b'FAIL')
    envelopes = [sign(dict(challenge,check=c,status='PASS',artifact_sha256=hashlib.sha256(artifacts[c]).hexdigest()),key,'sensor','release-review','qualification',now=100) for c in REQUIRED]
    if mode == 'tampered': artifacts[REQUIRED[0]] += b' '
    if mode == 'manifest': manifest += b' '
    scopes = {'sensor': REQUIRED if mode != 'scope' else REQUIRED[1:]}
    def run():
        return review_authenticated(manifest,digest,envelopes,{'sensor':key},scopes,challenge,artifacts,db=tmp_path/'ledger.sqlite',now=101)
    result=run()
    assert not result['publication_authorized'] and not result['production_ready']
    assert result['status'] == ('review_only' if mode in ('valid','replay') else 'blocked')
    if mode == 'replay': assert run()['status']=='blocked'
