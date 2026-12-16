import io
import json
from unittest.mock import patch

import pytest
from ollama_qualify import discover, qualify
from gitev.typed_patch import digest

D1 = 'd1:2b'
QWEN = 'qwen3.5:4b'
CATALOG = {D1: None, QWEN: 'a' * 64}


def select(*args, **kwargs):
    assert args[4] == [QWEN]
    assert kwargs['model'] == D1 and kwargs['budget'] == 1
    return {'status': 'advisory', 'strategy': QWEN}


def generate(*args, **kwargs):
    assert kwargs['model'] == QWEN
    original = b'def increment(x):\n    return x - 1\n'
    return {'content': json.dumps({'before_sha256': digest(original), 'old': 'x - 1', 'new': 'x + 1'})}


def test_catalog_entry_without_digest():
    data = json.dumps({'models': [{'name': D1}, {'name': QWEN, 'digest': 'a' * 64}]}).encode()
    with patch('urllib.request.OpenerDirector.open', return_value=io.BytesIO(data)):
        assert discover(11434) == CATALOG


def test_current_pair():
    result = qualify(discovery=lambda p: CATALOG, selector=select, generator=generate)
    assert result['status'] == 'review_only'
    assert not result['production_ready'] and not result['generated_code_executed']
    assert result['models'] == CATALOG
    assert not result['digests_available'][D1]
    assert result['checks'][QWEN]


@pytest.mark.parametrize('models', [{}, {QWEN: 'digest'}, {D1: None}, {D1: None, QWEN: None}])
def test_missing(models):
    result = qualify(discovery=lambda p: models, selector=lambda *a, **k: pytest.fail('must not select'))
    assert result['status'] == 'blocked'


def test_abstain():
    result = qualify(discovery=lambda p: CATALOG, selector=lambda *a, **k: {'status': 'blocked'},
                     generator=lambda *a, **k: pytest.fail('must not generate'))
    assert result['status'] == 'blocked' and not result['checks']['decision']


@pytest.mark.parametrize('changed', [{QWEN: 'a' * 64}, {D1: 'b' * 64, QWEN: 'a' * 64},
                                     {D1: None, QWEN: 'b' * 64}])
def test_model_change_blocks_qualification(changed):
    catalogs = iter([CATALOG, changed])
    result = qualify(discovery=lambda p: next(catalogs), selector=select, generator=generate)
    assert result['status'] == 'blocked' and not result['checks']['model_identity_stable']


def test_default_pair_over_http():
    original = b'def increment(x):\n    return x - 1\n'
    proposal = dict(before_sha256=digest(original), old='x - 1', new='x + 1')
    paths = []

    def respond(request, timeout):
        url = request if isinstance(request, str) else request.full_url
        paths.append(url.removeprefix('http://127.0.0.1:11434'))
        if paths[-1] == '/api/tags':
            reply = {'models': [{'name': D1}, {'name': QWEN, 'digest': 'a' * 64}]}
        elif paths[-1] == '/v1/systemone':
            body = json.loads(request.data)
            assert body['model'] == D1 and json.loads(body['state'])['regression_detected']
            reply = {'model': D1, 'answers': {'strategy': {'type': 'choice', 'choice': QWEN}}}
        else:
            body = json.loads(request.data)
            assert body['model'] == QWEN and body['stream'] and body['think'] is False
            assert set(body['format']['required']) == set(proposal)
            reply = {'model': QWEN, 'message': {'content': json.dumps(proposal)}, 'done': True}
        return io.BytesIO(json.dumps(reply).encode())

    with patch('urllib.request.OpenerDirector.open', side_effect=respond):
        assert qualify()['status'] == 'review_only'
    assert paths == ['/api/tags', '/v1/systemone', '/api/chat', '/api/tags']


def test_ambiguous_decision_model():
    data = json.dumps({'models': [{'name': D1}, {'name': D1, 'digest': 'other'}]}).encode()
    with patch('urllib.request.OpenerDirector.open', return_value=io.BytesIO(data)):
        assert qualify()['status'] == 'blocked'
