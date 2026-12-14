import pytest
from gitev.logic_bridge import compare

def record(project, logic=None, version='1.0.51'):
    return dict(project=project, commit='fixture', symbol='core.py::f', version=version, logic=logic or {'return':'x+1'})

def test_match():
    a,b=record('org/a'),record('org/b')
    result=compare([a,b])
    assert len(result['candidates'])==1
    assert result==compare([b,a])
    assert not result['execution_authorized']

def test_different():
    assert not compare([record('org/a'),record('org/b',version='2')])['candidates']
    assert not compare([record('org/a'),record('org/b',{'return':'x+2'})])['candidates']

def test_duplicate():
    with pytest.raises(ValueError):
        compare([record('org/a'),record('org/a')])
