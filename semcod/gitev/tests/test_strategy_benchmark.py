import json
from gitev.strategy_benchmark import run
from gitev.typed_patch import digest

def test_offline():
    rows=run()['rows']
    assert len(rows)==15
    assert [r['status'] for r in rows if r['strategy']=='deterministic']==['pass','pass','fail']
    assert all(r['tokens'] is None for r in rows if r['status']=='unavailable')

def test_injected():
    def backend(model,prompt,schema):
        data=json.loads(prompt)
        if model=='d1:2b': content={'strategy':'generate'}
        else:
            code=data['code']; old,new=('old.core','new.core') if 'old.core' in code else ('- 1','+ 1')
            content={'before_sha256':digest(code.encode()),'old':old,'new':new}
        return {'message':{'content':json.dumps(content)},'prompt_eval_count':10,'eval_count':5}
    rows=run(backend)['rows']
    assert all(r['status']=='pass' and r['tokens']==30 for r in rows if r['strategy'].startswith('d1+'))


def test_native_strategy_uses_system_one(monkeypatch):
    from io import BytesIO
    monkeypatch.setenv('OQLLM_API_KEY', 'test-key')
    monkeypatch.delenv('OQLLM_URL', raising=False)
    from gitev.strategy_benchmark import chat

    def send(self, req, timeout):
        assert req.full_url == 'https://api.oqllm.com/v1/decide'
        assert json.loads(req.data)['questions'][0]['type'] == 'choice'
        return BytesIO(b'{"model":"d1:2b","answers":{"strategy":"STOP"},"usage":{"input_tokens":11,"output_tokens":0}}')

    monkeypatch.setattr('urllib.request.OpenerDirector.open', send)
    result = chat('d1:2b', 'unknown task', {}, 11434)
    assert json.loads(result['message']['content']) == {'strategy': 'STOP'}
    assert result['prompt_eval_count'] == 11 and result['eval_count'] == 0
