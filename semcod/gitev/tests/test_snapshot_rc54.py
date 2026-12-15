import pytest
from gitev import multi_repo
from gitev.four_state import inventory


def test_independent_snapshot(tmp_path):
    a,b=tmp_path/'a',tmp_path/'b'
    for p in (a,b):
        p.mkdir(); (p/'code.py').write_text('x=1\n')
    out=tmp_path/'out'
    m=multi_repo.prepare({'org/a':a,'org/b':b},out)
    (out/'candidate/org/a/code.py').write_text('x=2\n')
    assert inventory(out/'baseline/org/a')==m['org/a']['files']==inventory(a)
    multi_repo.rollback(out)
    assert inventory(out/'candidate/org/a')==inventory(a)


def test_copy_drift(tmp_path,monkeypatch):
    a,b=tmp_path/'a',tmp_path/'b'
    for p in (a,b):
        p.mkdir(); (p/'code.py').write_text('x=1\n')
    copy=multi_repo.shutil.copytree
    def drift(src,dst,*args,**kwargs):
        result=copy(src,dst,*args,**kwargs)
        if src==a: (a/'code.py').write_text('x=2\n')
        return result
    monkeypatch.setattr(multi_repo.shutil,'copytree',drift)
    with pytest.raises(RuntimeError,match='copy drift'):
        multi_repo.prepare({'org/a':a,'org/b':b},tmp_path/'out')
