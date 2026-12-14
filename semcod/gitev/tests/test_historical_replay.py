import json
import pytest
from gitev.historical_replay import Recorder, load


def test_history(tmp_path):
    for side in ('baseline','candidate'):
        (tmp_path/side).mkdir()
        (tmp_path/side/'a.py').write_text('def f(): return 1\n')
    r=Recorder(tmp_path)
    r.capture('initial')
    (tmp_path/'candidate'/'a.py').rename(tmp_path/'candidate'/'b.py')
    r.capture('migration')
    (tmp_path/'candidate'/'b.py').rename(tmp_path/'candidate'/'a.py')
    r.capture('rollback')
    frames=load(r.path)
    assert len(frames)==3
    assert frames[1]['view']['moves']==[['a.py::f','b.py::f']]
    assert frames[2]['view']['moves']==[]
    assert frames[0]['view']==frames[2]['view']
    rows=r.path.read_text().splitlines(); f=json.loads(rows[1]); f['stage']='tampered'; rows[1]=json.dumps(f); r.path.write_text('\n'.join(rows)+'\n')
    with pytest.raises(ValueError): load(r.path)
