import json
import pytest
from gitev.grant_files import load_credentials
from gitev.recipe_execute import execute

def test_private_credentials(tmp_path):
    grant=tmp_path/'grant'; grant.write_text('{}')
    trust=tmp_path/'trust'; trust.write_text(json.dumps({'operator':'ab'*32})); trust.chmod(0o600)
    assert load_credentials(grant,trust,tmp_path/'state')['trust']['operator']==bytes.fromhex('ab'*32)
    trust.chmod(0o644)
    with pytest.raises(ValueError,match='private'): load_credentials(grant,trust,tmp_path/'state')
    with pytest.raises(ValueError,match='required'): load_credentials(None,trust,tmp_path/'state')

def test_direct_denied(tmp_path):
    plan={'schema':'wellmanifest.refactoring/plan/v1','version':2,'steps':[{'id':'a','operation':'observe.scan','after':[]}]}
    with pytest.raises(ValueError,match='authenticated transaction'): execute(plan,{},tmp_path/'out','image',tmp_path,{},local_policy={})
    assert not (tmp_path/'out').exists()
