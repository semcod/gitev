import pytest
from gitev.vram_estimation import estimate, prepare

P = dict(weight_bytes=2*1024**3,layers=32,kv_heads=8,key_dim=128,value_dim=128,kv_bytes_per_element=2,max_context=32768)

def test_context_and_parallel():
    a=estimate(P,4096)
    assert a['kv_bytes']==512*1024**2
    assert estimate(P,8192)['kv_bytes']==2*a['kv_bytes']
    assert estimate(P,4096,2)['required_mib']>a['required_mib']

def test_prepare():
    jobs=prepare([dict(id='a',model='m',context_tokens=4096),dict(id='b',model='m',required_mib=123)],{'m':P})
    assert jobs[0]['required_mib']==3687
    assert jobs[1]['required_mib']==123

@pytest.mark.parametrize('context',[0,-1,32769,True])
def test_invalid(context):
    with pytest.raises(ValueError): estimate(P,context)
