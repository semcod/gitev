import pytest
from gitev.candidate_selection import select
from gitev.parallel_strategy import STRATEGIES

def report():
    return dict(validation='exact_bytes_and_syntax_only', rows=[dict(strategy=s,status='pass',calls=i,tokens=i*10,seconds=1) for i,s in enumerate(STRATEGIES)],worktrees={s:{'semcod/a':dict(head='a',baseline_commit='a',changes='')} for s in ('baseline',*STRATEGIES)})

def test_rank():
    r=report(); r['rows'][0]['status']='fail'; r['rows'][1]['tokens']=None
    result=select(r); assert result['winner']=='qwen8b'; assert not result['publication_authorized']

def test_no_candidate():
    r=report()
    for row in r['rows']: row['status']='unavailable'
    assert select(r)['winner'] is None

def test_invalid():
    r=report(); r['worktrees']['baseline']['semcod/a']['changes']='M file'
    with pytest.raises(ValueError): select(r)
    r=report(); r['rows'].append(r['rows'][0])
    with pytest.raises(ValueError): select(r)
