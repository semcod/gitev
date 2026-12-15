from types import SimpleNamespace
from isolation_probe import assess, ROLES

def test_missing(tmp_path):
    def missing(name): raise KeyError(name)
    assert assess(tmp_path, missing)['status'] == 'blocked'

def test_duplicate(tmp_path):
    assert not assess(tmp_path, lambda name: SimpleNamespace(pw_uid=1000))['checks']['distinct_nonroot_uids']

def test_symlink(tmp_path):
    target = tmp_path / 'target'
    target.mkdir(mode=0o700)
    (tmp_path / 'operator').symlink_to(target)
    assert not assess(tmp_path, lambda name: SimpleNamespace(pw_uid=target.stat().st_uid))['checks']['operator_private_state']

def test_distinct(tmp_path):
    ids = { 'gitev-'+r: 1000+i for i,r in enumerate(ROLES)}
    report = assess(tmp_path, lambda name: SimpleNamespace(pw_uid=ids[name]))
    assert report['checks']['distinct_nonroot_uids']
    assert not report['production_ready']
