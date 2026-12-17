import json
from pathlib import Path

import pytest
from gitev.slm import plan
from gitev.slm import planfile as adapter


@pytest.fixture
def bound_slice(tmp_path):
    root = tmp_path / 'project'
    root.mkdir()
    (root / 'calc.py').write_text('def score(value):\n    return value * 2\n')
    (root / 'test_calc.py').write_text('from calc import score\n\ndef test_score():\n    assert score(2) == 4\n')
    bundle = tmp_path / 'bundle'
    pin = plan(root, bundle, [('calc.py', 'Simplify the arithmetic')], tests=['test_calc.py'])['pin']
    job, = json.loads((bundle / 'plan.json').read_text())['jobs']
    binding = tmp_path / 'binding.json'
    binding.write_text(json.dumps({
        'schema': adapter.BINDING_SCHEMA, 'repository': 'semcod/example', 'ticket_id': 'PLF-001',
        'run_id': 'pilot-run', 'session_id': 'session-1', 'actor': 'worker-a', 'claim_run_id': 'claim-1',
        'pin': pin, 'slice_urn': job['urn'], 'path': 'calc.py',
    }))
    return {
        'root': root, 'bundle': bundle, 'pin': pin, 'replies': tmp_path / 'replies',
        'binding_path': binding, 'events_path': tmp_path / 'events.jsonl',
        'model': 'qwen3.5:4b', 'url': 'https://api.oqllm.com',
    }, job


def observations(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_bound_run_exports_one_correlated_slice(bound_slice, monkeypatch):
    request, job = bound_slice
    dispatched = []

    def generate(*args, **kwargs):
        dispatched.append(kwargs['only'])
        return {'jobs': [{'status': 'written', 'model': 'qwen3.5:4b'}]}

    monkeypatch.setattr(adapter, 'run', generate)
    adapter.observed_run(**request)
    records = observations(request['events_path'])
    assert dispatched == [job['urn']]
    assert all(record['ticket_id'] == 'PLF-001' and record['repository'] == 'semcod/example' for record in records)
    started, model, finished = [record['event'] for record in records]
    assert [started['kind'], model['kind'], finished['kind']] == ['started', 'model_observed', 'finished']
    assert started['runtime'] == {'harness': 'semcod/gitev', 'requested_model': 'qwen3.5:4b'}
    assert model['runtime']['model'] == 'qwen3.5:4b'
    assert model['caused_by'] == started['event_id'] and finished['caused_by'] == model['event_id']
    assert finished['outcome'] == 'succeeded' and finished['reason_code'] == 'generation_written'
    assert all(event['claim_run_id'] == 'claim-1' for event in (started, model, finished))
    assert request['events_path'].stat().st_mode & 0o777 == 0o600

    with pytest.raises(FileExistsError):
        adapter.observed_run(**request)
    assert dispatched == [job['urn']]
    assert observations(request['events_path']) == records


def test_scope_mismatch_stops_before_writing_evidence(bound_slice, monkeypatch):
    request, _ = bound_slice
    binding = json.loads(request['binding_path'].read_text())
    binding['path'] = 'another.py'
    request['binding_path'].write_text(json.dumps(binding))
    monkeypatch.setattr(adapter, 'run', lambda *args, **kwargs: pytest.fail('must not dispatch'))
    with pytest.raises(ValueError, match='verified source file'):
        adapter.observed_run(**request)
    assert not request['events_path'].exists()


def test_failed_attempt_does_not_export_endpoint_error_text(bound_slice, monkeypatch):
    request, _ = bound_slice

    def fail(*args, **kwargs):
        raise OSError('private endpoint error')

    monkeypatch.setattr(adapter, 'run', fail)
    with pytest.raises(OSError):
        adapter.observed_run(**request)
    records = observations(request['events_path'])
    assert [record['event']['kind'] for record in records] == ['started', 'finished']
    assert records[1]['event']['outcome'] == 'failed'
    assert records[1]['event']['reason_code'] == 'generation_error'
    assert 'private endpoint error' not in request['events_path'].read_text()
