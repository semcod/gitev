import pytest
from gitev.executor_policy import LocalPolicy
from gitev.fingerprints import digest_json_strict
from gitev.recipe_execute import execute

def fixture():
    step=dict(id='a',after=[],operation='refactor.extract_function',arguments={'source':'org/a/a.py','target':'org/b/b.py'})
    plan=dict(schema='wellmanifest.refactoring/plan/v1',version=2,steps=[step])
    projects={'org/a':'a','org/b':'b'}
    policy=dict(plan_sha256=digest_json_strict(plan),projects=list(projects),operations=[step['operation']])
    return plan,projects,policy

def test_allowed():
    p,r,g=fixture(); LocalPolicy(g,p,r).check(p['steps'][0])

@pytest.mark.parametrize('change',['digest','operation','project','path'])
def test_denied(change):
    p,r,g=fixture()
    if change=='digest': g['plan_sha256']='bad'
    if change=='operation': g['operations']=[]
    if change=='project': g['projects']=['org/a']
    if change=='path':
        p['steps'][0]['arguments']['target']='org/c/b.py'; g['plan_sha256']=digest_json_strict(p)
    with pytest.raises(ValueError): LocalPolicy(g,p,r)

def test_repair_blocked(tmp_path):
    p,r,g=fixture(); out=tmp_path/'out'
    with pytest.raises(ValueError,match='implicit repairs'):
        execute(p,r,out,'image','suite',{},local_policy=g,model_repair_file='a.py',authorization_check=lambda:None)
    assert not out.exists()


def test_missing_policy(tmp_path):
    p,r,g=fixture(); out=tmp_path/'out'
    with pytest.raises(ValueError,match='local policy required'):
        execute(p,r,out,'image','suite',{},authorization_check=lambda:None)
    assert not out.exists()
