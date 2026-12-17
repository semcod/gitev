import json
from pathlib import Path
import pytest
from gitev.architecture_decision import project

REPORT=Path(__file__).resolve().parents[1]/'examples/multi-partition.json'

def test_deduplicate():
    p=project(json.loads(REPORT.read_text()),'a'*64,['scope://github.com/semcod/a'])
    assert len(p['candidates'])==1
    assert p['candidates'][0]['algorithms']==['connected','greedy','louvain']
    assert p['options']==['0','MORE_EVIDENCE','STOP']

def test_scope():
    assert not project(json.loads(REPORT.read_text()),'a'*64,[])['candidates']

def test_conflict():
    r=json.loads(REPORT.read_text()); r['variants'][2]['candidates'][0]['internal_edges']=99
    with pytest.raises(ValueError): project(r,'a'*64,['scope://github.com/semcod/a'])


def test_architecture_selection_over_oqllm(tmp_path, monkeypatch):
    from io import BytesIO
    monkeypatch.setenv('OQLLM_API_KEY', 'test-key')
    monkeypatch.delenv('OQLLM_URL', raising=False)
    from gitev.architecture_decision import decide
    from uriops import epoch
    registry = tmp_path / 'registry.json'
    registry.write_text(json.dumps({'revision': 'a'*64}))
    calls = []
    monkeypatch.setattr(epoch, 'validate_epoch', lambda *_: calls.append('verify'))

    class Native:
        def open(self, req, timeout):
            assert req.full_url == 'https://api.oqllm.com/v1/decide'
            payload = json.loads(req.data)
            assert payload['model'] == 'd1:2b' and payload['state']
            question = payload['questions'][0]
            assert question['id'] == 'choice'
            assert set(question['options']) == {'0', 'MORE_EVIDENCE', 'STOP'}
            return BytesIO(b'{"model":"d1:2b","answers":{"choice":"0"}}')

    result = decide(REPORT, registry, tmp_path, ['scope://github.com/semcod/a'], budget=1, opener=Native())
    assert result['status'] == 'advisory' and not result['execution_authorized']
    assert calls == ['verify', 'verify']
