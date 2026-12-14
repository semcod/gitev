import sys
from gitev.side_effects import compare


def test_effects(tmp_path, monkeypatch):
    (tmp_path/'effect_fixture.py').write_text('''from pathlib import Path
import os
def plain(x): return x
def write(x):
    Path('out').write_text(str(x))
    return x
def env(x):
    os.environ['EFFECT_TEST']='yes'
    return x
def output(x):
    print(x)
    return x
''')
    monkeypatch.syspath_prepend(str(tmp_path))
    cases=[{'id':'one','args':[1]}]
    for name in ('write','env','output'):
        assert compare('effect_fixture:plain','effect_fixture:'+name,cases)['cases'][0]['status']=='different'
    assert compare('effect_fixture:write','effect_fixture:write',cases)['observed_match']


def test_unknown():
    assert compare('missing_module:fn','missing_module:fn',[{'id':'one','args':[]}])['cases'][0]['status']=='unknown'
