from gitev import worker_sensors as s
from gitev.worker_scheduler import schedule
from gitev.mesh_analysis import digest


def test_observation(monkeypatch):
    body=dict(project='org/repo',commit='abc',operation='proc://gitev/history/analyze/v1')
    job=dict(body,job_id=digest(body))
    monkeypatch.setattr(s,'plan',lambda *a:[job])
    monkeypatch.setattr(s,'memory',lambda:2048)
    monkeypatch.setattr(s,'probe',lambda a:None)
    w=s.observe('.', ['org'],'cpu','epoch',2,0)
    assert w['gpu_observation'] is None
    assert schedule([job],[w],'epoch',w['observed_at'])['assignments'][0]['worker']=='cpu'
    monkeypatch.setattr(s,'memory',lambda:None)
    w=s.observe('.', ['org'],'cpu','epoch',2,0)
    assert not w['memory_observed']
    assert schedule([job],[w],'epoch',w['observed_at'])['pending']==[job['job_id']]
