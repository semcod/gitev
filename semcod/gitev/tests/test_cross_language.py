import sys, shutil
from pathlib import Path
import pytest
from gitev.cross_language import compare
C={'input':{'type':'integer'},'output':{'type':'integer'}}
CASES=[{'id':'negative','input':-3},{'id':'zero','input':0}]
BASE=Path(__file__).resolve().parents[1]/'examples/cross-language'
LEFT=[sys.executable,str(BASE/'increment.py')]
@pytest.mark.parametrize('engine,file',[('node','increment.js'),('php','increment.php')])
def test_native(engine,file):
    if not shutil.which(engine): pytest.skip('runtime missing')
    assert compare(C,CASES,LEFT,[engine,str(BASE/file)],trusted_local=True)['observed_match']
def test_difference():
    r=compare(C,CASES,LEFT,[sys.executable,'-c','print(0)'],trusted_local=True)
    assert not r['observed_match'] and r['cases'][0]['status']=='different'
def test_unknown():
    r=compare(C,CASES,LEFT,[sys.executable,'-c','print("bad")'],trusted_local=True)
    assert r['cases'][0]['status']=='unknown'
def test_trust():
    with pytest.raises(ValueError): compare(C,CASES,LEFT,LEFT)
def test_invalid_input():
    with pytest.raises(Exception): compare(C,[{'id':'x','input':'bad'}],LEFT,LEFT,trusted_local=True)
