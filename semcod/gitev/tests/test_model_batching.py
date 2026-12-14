import pytest
from gitev.model_batching import plan


def job(i,m,deps=()):
    return dict(id=i,model=m,depends_on=list(deps),required_mib=1024)


def test_grouping_and_dependencies():
    jobs=[job('a','d1'),job('b','qwen',['a']),job('c','d1'),job('d','qwen',['c'])]
    result=plan(jobs)
    assert [[j['id'] for j in b['jobs']] for b in result['batches']]==[['a','c'],['b','d']]
    assert result['model_switches']==1
    assert result==plan(list(reversed(jobs)))
    assert not result['execution_authorized']


def test_limit_and_warm():
    result=plan([job('a','d1'),job('b','d1'),job('c','qwen')],1,['qwen'])
    assert [b['model'] for b in result['batches']]==['qwen','d1','d1']


@pytest.mark.parametrize('jobs',[[job('a','d1',['b'])],[job('a','d1',['a'])],[job('a','d1'),job('a','qwen')]])
def test_invalid(jobs):
    with pytest.raises(ValueError): plan(jobs)
