import pytest
from gitev.supply_chain import inventory


def test_nested():
    meta = {'version':'1.0.0','license':'MIT','integrity':'fixture'}
    lock = {'lockfileVersion':3,'packages':{'':{},'node_modules/a':dict(meta, dependencies={'b':'1'}),'node_modules/a/node_modules/b':meta}}
    r = inventory(lock,['MIT'])
    assert r['sbom']['dependencies'][0]['dependsOn'] == ['node_modules/a/node_modules/b']
    assert r['status'] == 'review_only' and not r['execution_authorized']


def test_block():
    r = inventory({'lockfileVersion':2,'packages':{'node_modules/a':{'version':'1','dependencies':{'b':'1'}}}})
    assert r['status']=='blocked' and len(r['findings'])==3


def test_unsupported():
    with pytest.raises(ValueError):
        inventory({'lockfileVersion':1})
