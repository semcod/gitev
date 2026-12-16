import pytest
from gitev.gpu_scheduler import schedule, devices


def worker():
    return dict(id='gpu1',epoch='e',observed_at=100,slots=2,busy=0,gpu_observation='0, GPU, 16000, 10000',ollama_observation='NAME ID SIZE MODIFIED\nd1:2b abc 2GB now\nqwen3:4b def 3GB now')


def test_budget():
    jobs=[dict(id='a',model='d1:2b',required_mib=4000),dict(id='b',model='qwen3:4b',required_mib=7000)]
    r=schedule(jobs,[worker()],'e',100)
    assert len(r['assignments'])==1 and r['pending']==['b']
    assert not r['execution_authorized']
    assert schedule(jobs,[worker()],'e',200)['pending']==['a','b']


def test_invalid():
    with pytest.raises(ValueError): devices('0,GPU,100,200')
    with pytest.raises(ValueError): schedule([dict(id='a',model='x',required_mib=-1)],[worker()],'e',100)


def test_unknown_model():
    assert schedule([dict(id='a',model='missing',required_mib=1)],[worker()],'e',100)['pending']==['a']


def test_loaded_host_affinity():
    cold=worker(); cold['id']='cold'; cold['gpu_observation']='0,GPU,16000,5000'
    warm=worker(); warm['id']='warm'; warm['ollama_loaded_observation']='NAME ID SIZE PROCESSOR UNTIL\nd1:2b abc 2GB 100% GPU now'
    job=dict(id='a',model='d1:2b',required_mib=4000)
    r=schedule([job],[cold,warm],'e',100)
    assert r['assignments'][0]['worker']=='warm'
    assert r['assignments'][0]['host_model_loaded']
    warm['gpu_observation']='0,GPU,16000,3000'
    assert schedule([job],[warm,cold],'e',100)['assignments'][0]['worker']=='cold'


def test_duplicate_stale_worker():
    w=worker(); w['observed_at']=0
    with pytest.raises(ValueError): schedule([], [w,w], 'e',100)
