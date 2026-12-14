import json
import subprocess
import pytest
from gitev.container_effects import compare

@pytest.mark.parametrize('different',[False,True])
def test_compare(tmp_path,different):
    calls=[]
    def runner(cmd,**kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd,0,json.dumps(dict(result_sha256='a'*64,effects_sha256=('b' if different and len(calls)==2 else 'a')*64)), '')
    r=compare('a:f','b:f',[dict(id='x',args=[1])],left_root=tmp_path,right_root=tmp_path,image='python@sha256:'+'a'*64,runner=runner)
    assert r['observed_match'] is not different
    assert not r['execution_authorized']
    assert len(calls)==2
    assert all('--network=none' in c and '--read-only' in c and '--pull=never' in c for c in calls)
    assert calls[0][3]!=calls[1][3]

def test_unpinned(tmp_path):
    with pytest.raises(ValueError):
        compare('a:f','b:f',[dict(id='x',args=[])],left_root=tmp_path,right_root=tmp_path,image='python:latest')
