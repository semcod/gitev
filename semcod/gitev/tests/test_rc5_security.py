import pytest
from gitev.sandbox_transaction import execute_granted

@pytest.mark.parametrize('name', ['grants.sqlite','grants.sqlite-wal','grants.sqlite-shm','grants.sqlite-journal'])
@pytest.mark.parametrize('kind',['public','symlink'])
def test_ledger_boundary(tmp_path,name,kind):
    project=tmp_path/'project'; project.mkdir()
    suite=tmp_path/'suite'; suite.mkdir()
    state=tmp_path/'state'; state.mkdir(mode=0o700)
    entry=state/name
    if kind=='public':
        entry.touch(); entry.chmod(0o644)
    else:
        entry.symlink_to(tmp_path/'missing')
    with pytest.raises(ValueError,match='invalid authorization ledger'):
        execute_granted({}, {'a/b':project},tmp_path/'out','image',suite,{},policy={},envelope={},trust={},state=state)
