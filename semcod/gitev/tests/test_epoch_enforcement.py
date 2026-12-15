import json
import pytest
from gitev import recipe_execute as r, multi_repo
from gitev.fingerprints import digest_json_strict
from uriops.refresh import refresh

@pytest.mark.parametrize('drift',[None,'source','candidate'])
def test_guard(tmp_path, monkeypatch, drift):
    projects={}
    for key in ['org/a','org/b']:
        p=tmp_path/'src'/key; p.mkdir(parents=True); (p/'core.py').write_text('def f(x): return x+1\n'); projects[key]=str(p)
    prep=tmp_path/'prep'; multi_repo.prepare(projects,prep)
    rev=refresh(prep/'candidate',prep/'registry')['revision']
    plan=dict(schema='wellmanifest.refactoring/plan/v1',version=2,registry_revision=rev,steps=[dict(id='a',after=[],operation='observe.scan',arguments={'project':'org/a'})])
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=['observe.scan'])
    out=tmp_path/'run'
    def probe(*a,**kw):
        if drift:
            p=(tmp_path/'src' if drift=='source' else out/'candidate')/'org/a/core.py'; p.write_text('changed = True\n')
        return {'suite_passed':True}
    monkeypatch.setattr(r.integration,'run',probe)
    result=r.execute(plan,projects,out,'image','suite',{},local_policy=policy,authorization_check=lambda:None)
    assert result['status']==('rolled_back' if drift else 'sandbox_candidate'), result
    if drift: assert 'DRIFT' in result['error']
