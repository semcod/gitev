import json
from types import SimpleNamespace
import pytest
from gitev.session_orchestrator import run

def test_session(tmp_path):
    root=tmp_path/'root'; a=root/'org/a'; b=root/'org/b'; a.mkdir(parents=True); b.mkdir()
    plan=tmp_path/'plan'; plan.write_text('{"steps": []}'); roots=tmp_path/'roots'; roots.write_text(json.dumps({'org/a':'.','org/b':'.'}))
    config=dict(root=str(root),source=str(a),target=str(b),state=str(tmp_path/'state'),engine='podman')
    args=SimpleNamespace(trusted_local=True,plan=plan,suite=tmp_path,roots=roots,image='python@sha256:'+'a'*64,model_repair_file=None,model_port=11434,export=True,gif=False)
    args.local_policy = make_policy(tmp_path, plan)
    args.grant = tmp_path / "grant.json"; args.grant.write_text("{}")
    args.trust_file = tmp_path / "trust.json"; args.trust_file.write_text(json.dumps({"operator":"ab"*32})); args.trust_file.chmod(0o600)
    args.secure_state = tmp_path / "secure"
    def execute(*a,**kw):
        assert kw['engine']=='podman' and kw['record_replay']; return {'status':'sandbox_candidate'}
    def export(*a,**kw): raise ValueError('export error')
    r=run(config,args,executor=execute,readiness=lambda e:{'ready':True},exporter=export)
    assert r['status']=='sandbox_candidate' and r['export']=='failed' and not r['publication_authorized']
    with pytest.raises(ValueError,match='unavailable'): run(config,args,readiness=lambda e:{'ready':False})
    args.trusted_local=False
    with pytest.raises(ValueError,match='trusted-local'): run(config,args)

def test_session_ledger(tmp_path):
    root=tmp_path/'root'; a=root/'org/a'; b=root/'org/b'; a.mkdir(parents=True); b.mkdir()
    plan=tmp_path/'plan'; plan.write_text('{"steps": []}'); roots=tmp_path/'roots'; roots.write_text(json.dumps({'org/a':'.','org/b':'.'}))
    state=tmp_path/'state'
    config=dict(root=str(root),source=str(a),target=str(b),state=str(state),engine='podman')
    args=SimpleNamespace(trusted_local=True,plan=plan,suite=tmp_path,roots=roots,image='python@sha256:'+'a'*64,model_repair_file=None,model_port=11434,export=False,gif=False,tui=False)
    args.local_policy = make_policy(tmp_path, plan)
    args.grant = tmp_path / "grant.json"; args.grant.write_text("{}")
    args.trust_file = tmp_path / "trust.json"; args.trust_file.write_text(json.dumps({"operator":"ab"*32})); args.trust_file.chmod(0o600)
    args.secure_state = tmp_path / "secure"
    def fail(*a,**kw):
        assert json.loads(next((state/'session-status').glob('*.json')).read_text())['status']=='running'
        raise RuntimeError('failure')
    with pytest.raises(RuntimeError): run(config,args,executor=fail,readiness=lambda e:{'ready':True})
    assert json.loads(next((state/'session-status').glob('*.json')).read_text())['status']=='interrupted_or_failed'


def make_policy(tmp_path, plan):
    from gitev.fingerprints import digest_json_strict
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(dict(plan_sha256=digest_json_strict(json.loads(plan.read_text())),projects=["org/a","org/b"],operations=[])))
    return path
