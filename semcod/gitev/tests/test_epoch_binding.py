import json
import shutil
import subprocess
import pytest
from uriops.refresh import refresh
from gitev.epoch_binding import bind


def test_binding(tmp_path):
    source = tmp_path/'source'; sandbox = tmp_path/'sandbox'
    repo = source/'org'/'a'; repo.mkdir(parents=True)
    (repo/'a.py').write_text('def f(): return 1\n')
    subprocess.run(['git','init','-q',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'add','.'],check=True)
    subprocess.run(['git','-C',str(repo),'-c','user.name=Test','-c','user.email=test@example.org','commit','-qm','initial'],check=True)
    shutil.copytree(source,sandbox,ignore=shutil.ignore_patterns('.git'))
    def snap(root, name):
        out=tmp_path/name; refresh(root,out); return json.loads((out/'current.json').read_text())
    a,b=snap(source,'reg-a'),snap(sandbox,'reg-b')
    r=bind(a,b,source,sandbox,['org/a'])
    assert r['source_epoch'] != r['sandbox_epoch']
    assert not r['execution_authorized']
    with pytest.raises(ValueError): bind(a,b,source,sandbox,['org/b'])
    (sandbox/'org/a/a.py').write_text('def f(): return 2\n')
    with pytest.raises(ValueError): bind(a,b,source,sandbox,['org/a'])
    with pytest.raises(ValueError): bind(a,snap(sandbox,'reg-b'),source,sandbox,['org/a'])
