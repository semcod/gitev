import json
from gitev.operator_grant import main, issue
from gitev.execution_authorization import authorize, binding
from gitev.fingerprints import digest_json_strict
import pytest


def test_issue(tmp_path):
    key=tmp_path/'trust.json'
    assert main(['init-key','--trust-file',str(key),'--operator','operator'])==0
    assert key.stat().st_mode & 0o777 == 0o600
    assert main(['init-key','--trust-file',str(key),'--operator','operator'])==2
    root=tmp_path/'repos'; a=root/'org/a'; b=root/'org/b'; suite=tmp_path/'suite'
    for p in (a,b,suite): p.mkdir(parents=True)
    (a/'core.py').write_text('x=1\n')
    config=dict(root=str(root),source=str(a),target=str(b),engine='podman')
    plan={'steps':[]}; projects={'org/a':str(a),'org/b':str(b)}; roots={'org/a':'.','org/b':'.'}
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=[])
    image='python@sha256:'+'a'*64; out=tmp_path/'grant.json'
    issue(config,plan,policy,suite,roots,image,key,'operator',out)
    envelope=json.loads(out.read_text()); trust={k:bytes.fromhex(v) for k,v in json.loads(key.read_text()).items()}
    expected=binding(plan,projects,policy,image,suite,roots,'podman')
    assert authorize(envelope,trust,tmp_path/'ledger.sqlite',expected)['nonce_consumed']
    with pytest.raises(ValueError): authorize(envelope,trust,tmp_path/'ledger.sqlite',expected)
    with pytest.raises(FileExistsError): issue(config,plan,policy,suite,roots,image,key,'operator',out)
