import pytest
from gitev.multi_repo import prepare
from gitev.repair_integration import repair

@pytest.mark.parametrize('success',[True,False])
def test_repair(tmp_path, success):
    a=tmp_path/'a'; b=tmp_path/'b'; a.mkdir(); b.mkdir()
    original='from old.core import parse\n'
    (a/'client.py').write_text(original)
    (b/'core.py').write_text('def parse(x):\n    return x\n')
    out=tmp_path/'session'; prepare({'org/a':str(a),'org/b':str(b)},out)
    path=out/'candidate/org/a/client.py'
    def probe():
        ok=success and 'new.core' in path.read_text()
        return {'suite_passed':ok,'diff':{'changes':[{'before':'pass','after':'pass' if ok else 'fail','classification':'stable' if ok else 'regression'}]}}
    result=repair(out,'org/a/client.py','old.core','new.core',probe)
    assert result['status']==('sandbox_repaired' if success else 'repair_reverted')
    assert path.read_text()==(original.replace('old.core','new.core') if success else original)
    assert (a/'client.py').read_text()==original
    assert result['llm_calls']==0 and not result['publication_authorized']
    assert result['reuse_menus'][0]['total']>=1
