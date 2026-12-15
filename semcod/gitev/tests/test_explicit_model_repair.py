import pytest
from gitev import recipe_execute as r, multi_repo, model_repair
from gitev.fingerprints import digest_json_strict
from uriops.refresh import refresh

@pytest.mark.parametrize('mode',['missing','success','failure','drift'])
def test_explicit(tmp_path,monkeypatch,mode):
    projects={}
    for key in ['org/a','org/b']:
        p=tmp_path/'src'/key; p.mkdir(parents=True); (p/'core.py').write_text('def f(): return 0\n'); projects[key]=str(p)
    prep=tmp_path/'prep'; multi_repo.prepare(projects,prep)
    rev=refresh(prep/'candidate',prep/'registry')['revision']
    plan=dict(schema='wellmanifest.refactoring/plan/v1',version=2,registry_revision=rev,steps=[dict(id='a',after=[],operation='refactor.model_repair',arguments={'project':'org/a','source':'org/a/core.py'})])
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=['refactor.model_repair'])
    from gitev.model_authorization import PROFILE
    policy['model_profile']=PROFILE
    out=tmp_path/'run'
    def repair(out,source,probe,**kw):
        (out/'candidate'/source).write_text('def f(): return 1\n')
        if mode=='drift': (out/'candidate/org/b/core.py').write_text('pass\n')
        probe()
        return {'status':'repair_reverted' if mode=='failure' else 'sandbox_repaired'}
    monkeypatch.setattr(model_repair,'repair',repair)
    monkeypatch.setattr(r.integration,'run',lambda *a,**kw:{'suite_passed':True})
    if mode=='missing':
        with pytest.raises(ValueError,match='authenticated transaction'): r.execute(plan,projects,out,'image','suite',{},local_policy=policy)
        assert not out.exists(); return
    result=r.execute(plan,projects,out,'image','suite',{},local_policy=policy,authorization_check=lambda:None)
    assert result['status']==('sandbox_candidate' if mode=='success' else 'rolled_back'),result
    assert (out/'candidate/org/a/core.py').read_text()==('def f(): return 1\n' if mode=='success' else 'def f(): return 0\n')

def test_explicit_forwards_qwen25_profile_generators(tmp_path,monkeypatch):
    projects={}
    for key in ['org/a','org/b']:
        p=tmp_path/'src'/key; p.mkdir(parents=True); (p/'core.py').write_text('def f(): return 0\n'); projects[key]=str(p)
    prep=tmp_path/'prep'; multi_repo.prepare(projects,prep)
    rev=refresh(prep/'candidate',prep/'registry')['revision']
    plan=dict(schema='wellmanifest.refactoring/plan/v1',version=2,registry_revision=rev,steps=[dict(id='a',after=[],operation='refactor.model_repair',arguments={'project':'org/a','source':'org/a/core.py'})])
    from gitev.model_authorization import QWEN25_PROFILE
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=['refactor.model_repair'],model_profile=QWEN25_PROFILE)
    seen=[]
    def repair(out,source,probe,**kw):
        seen.append(kw.get('generators'))
        (out/'candidate'/source).write_text('def f(): return 1\n'); probe()
        return {'status':'sandbox_repaired'}
    monkeypatch.setattr(model_repair,'repair',repair)
    monkeypatch.setattr(r.integration,'run',lambda *a,**kw:{'suite_passed':True})
    res=r.execute(plan,projects,tmp_path/'run','image','suite',{},local_policy=policy,authorization_check=lambda:None)
    assert res['status']=='sandbox_candidate' and seen==[['qwen2.5-coder:3b']]
