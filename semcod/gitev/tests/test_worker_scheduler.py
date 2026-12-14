from gitev.worker_scheduler import schedule
from gitev.mesh_analysis import digest
import pytest


def test_placement():
    jobs=[]
    for p in ('a','b','c'):
        body=dict(project='org/'+p, commit='abc', operation='proc://gitev/history/analyze/v1')
        jobs.append(dict(body,job_id=digest(body)))
    w=dict(id='cpu',epoch='e',observed_at=100,slots=2,busy=0,ram_mb=1024,operations=[jobs[0]['operation']],repositories={j['project']:'abc' for j in jobs})
    result=schedule(jobs,[w],'e',110)
    assert len(result['assignments'])==2 and len(result['pending'])==1
    assert result==schedule(jobs[::-1],[w],'e',110)
    assert not result['execution_authorized']
    assert not schedule(jobs,[w],'e',200)['assignments']
    assert not schedule(jobs,[w],'other',110)['assignments']
    with pytest.raises(ValueError): schedule(jobs+jobs,[w],'e',110)
