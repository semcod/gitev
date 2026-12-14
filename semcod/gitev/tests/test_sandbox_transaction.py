import pytest
from gitev.sandbox_transaction import exclusive, execute_granted
from gitev import sandbox_transaction as tx, recipe_execute

def test_lock(tmp_path):
    p=tmp_path/'project'; p.mkdir(); projects={'a/b':p}
    with exclusive(projects,tmp_path/'locks'):
        with pytest.raises(ValueError,match='busy'):
            with exclusive(projects,tmp_path/'locks'): pass
    with exclusive(projects,tmp_path/'locks'): pass

def test_granted(tmp_path,monkeypatch):
    p=tmp_path/'project'; p.mkdir(); projects={'a/b':p}
    calls=[]
    monkeypatch.setattr(tx,'binding',lambda *a: 'digest')
    monkeypatch.setattr(tx,'authorize',lambda *a: calls.append('authorized'))
    def run(*a,**kw):
        kw['authorization_check'](); calls.append('executed'); return {'status':'ok'}
    monkeypatch.setattr(recipe_execute,'execute',run)
    assert execute_granted({},projects,tmp_path/'out','image',p,{},policy={},envelope={},trust={},state=tmp_path/'state')['status']=='ok'
    assert calls==['authorized','executed']
