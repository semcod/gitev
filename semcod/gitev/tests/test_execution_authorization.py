import pytest
from gitev.execution_authorization import authorize
from gitev.mesh_auth import sign

def test_grant(tmp_path):
    key=b'x'*32; trust={'operator':key}; db=tmp_path/'ledger.sqlite'
    grant=sign({'binding':'a'*64,'nonce':'b'*64},key,'operator','recipe-executor','execution-grant',100)
    with pytest.raises(ValueError): authorize(grant,trust,db,'c'*64,now=100)
    assert authorize(grant,trust,db,'a'*64,now=100)['nonce_consumed']
    with pytest.raises(ValueError): authorize(grant,trust,db,'a'*64,now=100)
    with pytest.raises(ValueError): authorize(grant,trust,db,'a'*64,now=401)
