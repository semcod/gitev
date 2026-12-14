import pytest
from gitev.behavioral_similarity import compare

CASES=[{'id':'zero','args':[0]},{'id':'negative','args':[-3]},{'id':'positive','args':[4]}]

def test_equivalent():
    r=compare(lambda x:x+1,lambda x:1+x,CASES)
    assert r['observed_match'] and not r['behavioral_verified'] and not r['execution_authorized']

def test_difference():
    assert not compare(lambda x:x+1,lambda x:x+2,CASES)['observed_match']

def test_mutation():
    def a(x): x.append(1); return 0
    def b(x): return 0
    cases=[{'id':'list','args':[[]]}]
    assert not compare(a,b,cases)['observed_match']
    assert cases[0]['args']==[[]]

def test_exceptions():
    def a(x): raise ValueError('a')
    def b(x): raise ValueError('b')
    assert compare(a,a,CASES)['observed_match']
    assert not compare(a,b,CASES)['observed_match']

def test_invalid():
    with pytest.raises(ValueError): compare(abs,abs,[])
    with pytest.raises(ValueError): compare(abs,abs,CASES+CASES)
    assert not compare(lambda x:object(),abs,CASES)['observed_match']
