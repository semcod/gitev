import json
import pytest
from uriops.refresh import refresh
from gitev.reuse_registry import lookup


def test_lookup(tmp_path):
    root=tmp_path/'repos'
    for org in ('alpha','beta'):
        p=root/org/'tools'; p.mkdir(parents=True)
        (p/'core.py').write_text('def parse(x):\n    return x+1\n')
        (p/'pyproject.toml').write_text('[project]\nname="tools"\nversion="1"\n[project.scripts]\nparse="core:parse"\n')
    out=tmp_path/'registry'; refresh(root,out)
    snap=json.loads((out/'current.json').read_text()); rev=snap['revision']
    scopes=['scope://github.com/alpha/tools','scope://github.com/beta/tools']
    menu=lookup(snap,root,rev,scopes,'parse')
    assert menu['total']==4 and not menu['execution_authorized']
    assert menu==lookup(snap,root,rev,scopes[::-1],'parse')
    assert lookup(snap,root,rev,scopes[:1],'parse')['total']==2
    assert lookup(snap,root,rev,scopes,'missing')['total']==0
    assert lookup(snap,root,rev,scopes,fingerprint=snap['symbols'][0]['ast'])['total']==2
    (root/'alpha/tools/core.py').write_text('def parse(x):\n    return x+2\n')
    with pytest.raises(ValueError,match='WORKSPACE_CHANGED'): lookup(snap,root,rev,scopes,'parse')
    refresh(root,out); new=json.loads((out/'current.json').read_text())
    with pytest.raises(ValueError,match='STALE_DECISION'): lookup(new,root,rev,scopes,'parse')
