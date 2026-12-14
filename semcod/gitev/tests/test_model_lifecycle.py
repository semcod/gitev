import pytest
from gitev.model_lifecycle import plan
from gitev.model_batching import plan as batch


def test_retention():
    b=batch([dict(id='a',model='d1'),dict(id='b',model='qwen',depends_on=['a']),dict(id='c',model='d1',depends_on=['b'])])['batches']
    r=plan(b,owned=['d1','qwen'],max_keep=90)
    assert [s['keep_alive_seconds'] for s in r['steps']]==[90,0,0]
    assert not r['execution_authorized']


def test_protection():
    b=[dict(model='d1',jobs=[dict(model='d1')]),dict(model='qwen',jobs=[dict(model='qwen')])]
    assert all(s['keep_alive_seconds'] is None for s in plan(b,owned=['d1'],active=['d1'])['steps'])


def test_invalid():
    with pytest.raises(ValueError): plan([],idle_seconds=-1)
    with pytest.raises(ValueError): plan([dict(model='a',jobs=[dict(model='b')])])
