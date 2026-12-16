import copy
import pytest
from gitev.model_authorization import DEFAULT_PROFILE, PROFILE, QWEN35_PROFILE, validate_profile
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

def test_qwen35_profile_default_accepted_and_qwen25_rejected():
    plan={'steps':STEPS}
    assert DEFAULT_PROFILE == QWEN35_PROFILE
    policy=dict(plan_sha256=digest_json_strict(plan),projects=['org/a'],operations=['refactor.model_repair'],model_profile=copy.deepcopy(QWEN35_PROFILE))
    gate=LocalPolicy(policy,plan,{'org/a':'a'})
    assert gate.model_profile['generators']==['qwen3.5:4b']
    for bad in (['bielik'],['qwen2.5-coder:3b'],['qwen3.5:4b','extra']):
        broken=copy.deepcopy(QWEN35_PROFILE); broken['generators']=bad
        with pytest.raises(ValueError): validate_profile({'model_profile':broken},STEPS,11434)


def test_default_decision_binding():
    assert DEFAULT_PROFILE['decision'] == 'd1:2b'
    assert DEFAULT_PROFILE['generators'] == ['qwen3.5:4b']
    altered = dict(DEFAULT_PROFILE, decision='qwen3.5:4b')
    with pytest.raises(ValueError):
        validate_profile({'model_profile': altered}, STEPS, 11434)


def test_stale_signed_policy_is_not_reinterpreted():
    for profile in (QWEN35_PROFILE, PROFILE):
        old = dict(profile, decision='d1:3b')
        with pytest.raises(ValueError):
            validate_profile({'model_profile': old}, STEPS, 11434)
