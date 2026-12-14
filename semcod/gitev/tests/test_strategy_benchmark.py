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
        if model=='d1:3b': content={'strategy':'generate'}
        else:
            code=data['code']; old,new=('old.core','new.core') if 'old.core' in code else ('- 1','+ 1')
            content={'before_sha256':digest(code.encode()),'old':old,'new':new}
        return {'message':{'content':json.dumps(content)},'prompt_eval_count':10,'eval_count':5}
    rows=run(backend)['rows']
    assert all(r['status']=='pass' and r['tokens']==30 for r in rows if r['strategy'].startswith('d1+'))
