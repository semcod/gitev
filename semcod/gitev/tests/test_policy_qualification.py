import hashlib
from gitev.policy_qualification import review
import pytest


def test_fail_closed(tmp_path):
    policy = tmp_path/'policy'; policy.write_text('fixture')
    bridge = tmp_path/'bridge.py'; bridge.write_text('def run(checker, policy, facts, digest):\n return {"status": "BLOCKED", "facts": facts}\n')
    report = {'winner':'deterministic','behavioral_verified':True,'results':{'baseline':{'status':'pass','tests':['a']},'deterministic':{'status':'pass','tests':['a']}}}
    result = review(report, bridge, 'unused', 'unused', policy, hashlib.sha256(policy.read_bytes()).hexdigest())
    assert result['facts']['BASELINE_READY']
    assert not result['facts']['DYNAMIC_VERIFIED']
    assert not result['publication_authorized']
    assert result['status']=='BLOCKED'
    with pytest.raises(ValueError):
        review(report, bridge, 'unused','unused',policy,'wrong')
