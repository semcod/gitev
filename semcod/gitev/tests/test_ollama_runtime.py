import io
import json

import pytest

from gitev.live import Events
from gitev.ollama_runtime import select
from uriops.discovery import digest
from uriops.epoch import inventory


@pytest.fixture(autouse=True)
def cloud_key(monkeypatch):
    monkeypatch.setenv('OQLLM_API_KEY', 'test-key')
    monkeypatch.delenv('OQLLM_URL', raising=False)


@pytest.fixture
def scenario(tmp_path):
    root = tmp_path / 'workspace'
    repo = root / 'org' / 'repo'
    repo.mkdir(parents=True)
    source = repo / 'a.py'
    source.write_text('x=1')
    body = {'inventory': inventory(root)}
    registry = tmp_path / 'registry.json'
    registry.write_text(json.dumps(body | {'revision': digest(body)}))
    events = Events(tmp_path / 'events', 'test')
    requests = []

    def run(choice='qwen3.5:4b', *, reply=None, drift=False, budget=1,
            after='fail', strategies=('qwen3.5:4b',), **kwargs):
        def snap(status):
            return {'image': 'python', 'probes': {'syntax': {'status': 'pass'},
                    'unit': {'status': status, 'log': 'private test output'}}}

        class Backend:
            def open(self, req, timeout):
                requests.append((req.full_url, json.loads(req.data), timeout))
                if drift:
                    source.write_text('x=2')
                if reply is not None:
                    return io.BytesIO(reply)
                return io.BytesIO(json.dumps({'model': 'd1:2b', 'answers': {'strategy': choice}}).encode())

        result = select({'before': snap('pass'), 'after': snap(after)}, registry, root,
                        events, strategies, budget=budget, opener=Backend(), **kwargs)
        assert not result['execution_authorized']
        return result

    return run, requests


def test_native_decision(scenario):
    run, calls = scenario
    result = run(model='d1:2b')
    assert result['status'] == 'advisory'
    assert result['strategy'] == 'qwen3.5:4b'
    assert result['decision_event_id'] is None
    (url, body, timeout), = calls
    assert url == 'https://api.oqllm.com/v1/decide' and timeout == 90
    assert body['model'] == 'd1:2b' and body['offline'] is True
    assert 'context' not in body and 'private test output' not in json.dumps(body['state'])
    state = body['state']
    assert state['regression_detected'] and state['evidence_complete']
    assert state['evidence'][1] == dict(sensor='unit', classification='regression', before='pass', after='fail')
    question = body['questions'][0]
    assert question['id'] == 'strategy' and question['type'] == 'choice'
    assert set(question['options']) == {'qwen3.5:4b', 'STOP'}


def test_default_and_abstention(scenario):
    run, calls = scenario
    assert run('deterministic', strategies=['deterministic'])['strategy'] == 'deterministic'
    assert run('STOP')['reason'] == 'MODEL_ABSTAINED'
    assert len(calls) == 2


@pytest.mark.parametrize('kwargs', [
    {'after': 'pass'}, {'after': 'unavailable'}, {'budget': 0}, {'budget': True},
    {'model': 'qwen3.5:4b'}, {'port': 0}, {'port': True}, {'strategies': ['unknown']},
    {'strategies': ['deterministic', 'deterministic']},
])
def test_preconditions_do_not_call_backend(scenario, kwargs):
    run, calls = scenario
    assert run(**kwargs)['status'] == 'blocked'
    assert not calls


@pytest.mark.parametrize('kwargs', [
    {'choice': 'qwen3:8b'}, {'drift': True}, {'reply': b'{'}, {'reply': b' ' * 65537},
    {'reply': b'{"model":"d1:3b","answers":{"strategy":"qwen3.5:4b"}}'},
    {'reply': b'{"model":"d1:2b","answers":{"strategy":[]}}'},
    {'reply': b'{"model":"d1:2b","answers":{"strategy":"other"}}'},
])
def test_invalid_or_stale_response_no_retry(scenario, kwargs):
    run, calls = scenario
    assert run(**kwargs)['status'] == 'blocked'
    assert len(calls) == 1
