import pytest
from gitev.property_behavior import main, check

def test_requires_trust():
    with pytest.raises(SystemExit): main(['--left','a:b','--right','a:b'])

def test_difference():
    pytest.importorskip('hypothesis')
    def a(x:int): return x
    def b(x:int): return abs(x)
    report=check(a,b)
    assert report['counterexamples'][0]['args'][0]<0
    assert not report['execution_authorized']

def test_match():
    pytest.importorskip('hypothesis')
    def a(x:int): return x+1
    def b(x:int): return 1+x
    assert check(a,b)['status']=='no_difference_found'
