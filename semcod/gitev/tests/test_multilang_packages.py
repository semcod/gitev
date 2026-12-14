import json
import pytest
from gitev.multilang_packages import lookup

@pytest.mark.parametrize('eco,name,version,data,purl',[
 ('npm','@scope/lib','1.0.0',{'versions':{'1.0.0':{'name':'@scope/lib','version':'1.0.0'}}},'pkg:npm/%40scope/lib@1.0.0'),
 ('cargo','serde','1.0.0',{'crate':{'id':'serde'},'versions':[{'crate':'serde','num':'1.0.0'}]},'pkg:cargo/serde@1.0.0'),
 ('composer','vendor/lib','1.0.0',{'packages':{'vendor/lib':[{'name':'vendor/lib','version':'1.0.0'}]}},'pkg:composer/vendor/lib@1.0.0')])
def test_lookup(eco,name,version,data,purl):
    row=lookup(eco,name,version,online=True,fetch=lambda _:json.dumps(data).encode())
    assert row['purl']==purl and not row['execution_authorized']

def test_block():
    with pytest.raises(ValueError): lookup('npm','abc')
    with pytest.raises(ValueError): lookup('npm','../abc',online=True)
    with pytest.raises(ValueError): lookup('npm','abc','1',online=True,fetch=lambda _:b'{"versions":{"1":{"name":"other","version":"1"}}}')
