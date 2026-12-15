import hashlib
import os
import pytest
from gitev.sandbox_transaction import exclusive, execute_granted
from gitev.grant_files import load_credentials

def test_lock_permissions(tmp_path):
    p=tmp_path/'project'; p.mkdir(); d=tmp_path/'locks'; d.mkdir(mode=0o700)
    f=d/(hashlib.sha256(str(p.resolve()).encode()).hexdigest()+'.lock')
    f.touch(); f.chmod(0o644)
    with pytest.raises(ValueError,match='invalid lock'): 
        with exclusive({'a/b':p},d): pass

def test_trust_hardlink(tmp_path):
    p=tmp_path/'trust'; p.write_text('{}'); p.chmod(0o600); os.link(p,tmp_path/'alias')
    with pytest.raises(ValueError,match='private'): load_credentials('grant',p,tmp_path/'state')

@pytest.mark.parametrize('kind',['suite','output','ledger'])
def test_state_boundary(tmp_path,kind):
    p=tmp_path/'project'; p.mkdir(); state=tmp_path/'state'; state.mkdir(mode=0o700)
    suite=tmp_path/'suite'; suite.mkdir(); out=tmp_path/'out'
    if kind=='suite': suite=state
    if kind=='output': out=state/'out'
    if kind=='ledger': (state/'grants.sqlite').symlink_to(tmp_path/'missing')
    with pytest.raises(ValueError,match='overlaps|invalid authorization ledger'):
        execute_granted({}, {'a/b':p},out,'image',suite,{},policy={},envelope={},trust={},state=state)
