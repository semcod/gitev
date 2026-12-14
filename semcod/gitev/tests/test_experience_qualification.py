from gitev.experience_qualification import qualify
from gitev.urt_learning import digest
from test_urt_learning import fixture


def test_replay_and_duplicates():
    rows = fixture(1,'train') + fixture(2,'train') + fixture(3,'holdout')
    result = qualify(rows+rows,'import','py311')
    assert result['candidates'][0]['qualification'] == 'static_replay_only'
    assert result['ranking'][0]['attempts'] == 3
    assert not result['execution_authorized']
    assert result == qualify(list(reversed(rows)), 'import','py311')


def test_conflicting_attempt_payload():
    rows = fixture(1,'train') + fixture(2,'train') + fixture(3,'holdout')
    extra = fixture(1,'holdout')
    for r in extra:
        r['event_id'] += '-extra'
    m = extra[-1]['metadata']['gitev_learning']
    m['refs'] = {k:v+'-extra' for k,v in m['refs'].items()}
    result = qualify(rows+extra,'import','py311')
    assert result['conflicting_attempts'] == ['1']
    assert not result['ranking']
    assert all(c['qualification']=='blocked' for c in result['candidates'])


def test_missing_evidence_blocks():
    rows = fixture(1,'train') + fixture(2,'train') + fixture(3,'holdout')
    result = qualify(rows + fixture(4,'train')[1:], 'import','py311')
    assert result['rejected'] == 1
    assert result['candidates'][0]['qualification'] == 'blocked'
