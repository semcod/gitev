import json
import pytest
from gitev.multi_repo import prepare
from gitev.model_repair import repair
from gitev.typed_patch import digest

@pytest.mark.parametrize('success',[True,False])
def test_model_repair(tmp_path,success):
    a=tmp_path/'a'; a.mkdir(); original='def f():\n    return 0\n'; (a/'a.py').write_text(original)
    b=tmp_path/'b'; b.mkdir(); (b/'b.py').write_text('pass'); out=tmp_path/'session'; prepare({'org/a':str(a),'org/b':str(b)},out)
    path=out/'candidate/org/a/a.py'
    def probe():
        ok=success and 'return 1' in path.read_text()
        return {'results':{'baseline':{},'candidate':{}},'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression'}]}}
    def selector(diag,registry,*args,**kwargs):
        return {'status':'advisory','strategy':'qwen3:4b','registry_revision':json.loads(registry.read_text())['revision']}
    seen=[]
    def generator(prompt,*args,**kwargs):
        seen.append(prompt)
        return {'content':json.dumps({'before_sha256':digest(original.encode()),'old':'return 0','new':'return 1'})}
    result=repair(out,'org/a/a.py',probe,selector=selector,generator=generator)
    assert result['status']==('sandbox_repaired' if success else 'repair_reverted')
    assert path.read_text()==(original.replace('return 0','return 1') if success else original)
    assert (a/'a.py').read_text()==original
    assert result['llm_calls']==2 and not result['publication_authorized']
    assert seen and {'module':'a','symbol':'f'} in json.loads(seen[0].splitlines()[-1])['available_symbols']
