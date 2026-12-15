import copy
import pytest
from gitev.model_authorization import PROFILE, QWEN25_PROFILE, validate_profile
from gitev.executor_policy import LocalPolicy
from gitev.fingerprints import digest_json_strict

STEPS=[{'operation':'refactor.model_repair','arguments':{'project':'org/a','source':'org/a/core.py'}}]

def test_profile_required():
    plan={'steps':STEPS}
    policy=dict(plan_sha256=digest_json_strict(plan),projects=['org/a'],operations=['refactor.model_repair'])
    with pytest.raises(ValueError): LocalPolicy(policy,plan,{'org/a':'a'})
    policy['model_profile']=copy.deepcopy(PROFILE)
    LocalPolicy(policy,plan,{'org/a':'a'})

@pytest.mark.parametrize('key',list(PROFILE))
def test_changed_profile(key):
    profile=copy.deepcopy(PROFILE); profile[key]='changed'
    with pytest.raises(ValueError): validate_profile({'model_profile':profile},STEPS,11434)

def test_endpoint_and_unused():
    with pytest.raises(ValueError): validate_profile({'model_profile':PROFILE},STEPS,1234)
    with pytest.raises(ValueError): validate_profile({'model_profile':PROFILE},[],11434)
    validate_profile({},[],11434)

def test_qwen25_profile_accepted_and_immutable():
    plan={'steps':STEPS}
    policy=dict(plan_sha256=digest_json_strict(plan),projects=['org/a'],operations=['refactor.model_repair'],model_profile=copy.deepcopy(QWEN25_PROFILE))
    gate=LocalPolicy(policy,plan,{'org/a':'a'})
    assert gate.model_profile['generators']==['qwen2.5-coder:3b']
    for bad in (['bielik'],['qwen2.5-coder:3b','extra']):
        broken=copy.deepcopy(QWEN25_PROFILE); broken['generators']=bad
        with pytest.raises(ValueError): validate_profile({'model_profile':broken},STEPS,11434)
