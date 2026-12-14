import pytest
from gitev.vram_calibration import calibrate

JOB = dict(id='j', model='m', model_digest='sha256:example', device='gpu-a', runtime='ollama-test', context_tokens=1024, required_mib=4000)
SAMPLE = dict(JOB, id='sample', peak_mib=5000)

def test_persistent_calibration(tmp_path):
    db = tmp_path/'vram.db'
    assert calibrate(db,[JOB],{})[0]['required_mib']==4000
    assert calibrate(db,[JOB],{},[SAMPLE])[0]['required_mib']==6000
    result=calibrate(db,[JOB],{},[SAMPLE])[0]
    assert result['calibration']['samples']==1
    assert result['required_mib']==6000
    assert calibrate(db,[dict(JOB,device='gpu-b')],{})[0]['required_mib']==4000

def test_conflict(tmp_path):
    db=tmp_path/'vram.db'
    calibrate(db,[JOB],{},[SAMPLE])
    with pytest.raises(ValueError):
        calibrate(db,[JOB],{},[dict(SAMPLE,peak_mib=6000)])

def test_floor(tmp_path):
    assert calibrate(tmp_path/'vram.db',[JOB],{},[dict(SAMPLE,peak_mib=1000)])[0]['required_mib']==4000
