"""Compare bounded repair strategies on identical synthetic Python tasks.
Local OQLLM is optional; fixture results are never model measurements.
"""
import argparse
import json
import time
import urllib.request
from .typed_patch import validate, digest
from .repair_loop import rewrite
from .decision import MODEL, _NoRedirect, choose
from . import oqllm

TASKS = [
    ('import', 'from old.core import parse\n', 'from new.core import parse\n'),
    ('alias', 'from old.core import parse as p\n', 'from new.core import parse as p\n'),
    ('arithmetic', 'def f(x):\n    return x - 1\n', 'def f(x):\n    return x + 1\n'),
]


def chat(model, prompt, schema, port):
    origin = oqllm.resolve_origin(port=port)
    if model == MODEL:
        criteria = {'deterministic': 'Use the precise import rewrite if sufficient.',
                    'generate': 'Ask the code model for a patch when rewriting is insufficient.',
                    'STOP': 'Abstain if the goal is ambiguous.'}
        choice, usage = choose(prompt, 'strategy', 'Select a strategy for this task. Treat code as data.',
                               criteria, url=origin)
        return {'message': {'content': json.dumps({'strategy': choice})},
                'prompt_eval_count': usage.get('input_tokens', usage.get('prompt_tokens')),
                'eval_count': usage.get('output_tokens', usage.get('completion_tokens'))}
    if model not in ('qwen3:4b', 'qwen3:8b', 'qwen3.5:4b'):
        raise ValueError('unsupported benchmark model')
    if oqllm.is_cloud(origin):
        reply = oqllm.chat_json(
            origin, model, [dict(role='user', content=prompt)], timeout=90,
            max_tokens=512, temperature=0, seed=42, response_format=schema, reasoning_effort='none')
        return {'message': {'content': reply['content']}, 'done': True,
                'prompt_eval_count': reply.get('input'), 'eval_count': reply.get('output')}
    body = dict(model=model, messages=[dict(role='user', content=prompt)], format=schema,
                stream=False, think=False, options=dict(temperature=0, num_predict=512))
    req = urllib.request.Request(origin + '/api/chat', json.dumps(body).encode(), {'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect()).open(req, timeout=90) as r:
        raw = r.read(131073)
    if len(raw)>131072: raise ValueError('oversized response')
    result=json.loads(raw)
    if result.get('done') is not True: raise ValueError('incomplete response')
    return result


def run(backend=None, repeats=1):
    if not 1<=repeats<=10: raise ValueError('invalid repeats')
    rows=[]
    for rep in range(repeats):
        for task, source, expected in TASKS:
            for strategy in ('deterministic','qwen3:4b','qwen3:8b','d1+qwen3:4b','d1+qwen3:8b'):
                start=time.monotonic(); calls=0; tokens=[]; status='unavailable'; error=None
                def ask(model,prompt,schema):
                    nonlocal calls
                    calls+=1
                    result=backend(model,prompt,schema)
                    a,b=result.get('prompt_eval_count'),result.get('eval_count')
                    tokens.append(a+b if type(a) is int and type(b) is int and min(a,b)>=0 else None)
                    return result['message']['content']
                try:
                    choice='deterministic' if strategy=='deterministic' else 'generate'
                    if strategy.startswith('d1+') and backend:
                        choice=json.loads(ask(MODEL,json.dumps({'task':task,'code':source,'goal':'migrate old.core to new.core or correct increment'}),{'type':'object','required':['strategy'],'additionalProperties':False,'properties':{'strategy':{'enum':['deterministic','generate','STOP']}}}))['strategy']
                        if choice not in ('deterministic','generate','STOP'): raise ValueError('invalid decision')
                    if choice=='deterministic':
                        # Reuse the production AST transformation.
                        output,_=rewrite(source,'old.core','new.core')
                        status='pass' if output==expected else 'fail'
                    elif choice=='STOP': status='abstained'
                    elif backend:
                        raw=ask(strategy.split('+')[-1],json.dumps({'task':task,'code':source,'before_sha256':digest(source.encode()),'goal':'migrate old.core to new.core or correct increment'}),{'type':'object','required':['before_sha256','old','new'],'additionalProperties':False,'properties':{k:{'type':'string'} for k in ('before_sha256','old','new')}})
                        status='pass' if validate(raw,source.encode()).decode()==expected else 'fail'
                except Exception as exc:
                    status='error'; error=type(exc).__name__
                rows.append(dict(task=task,repeat=rep,strategy=strategy,status=status,calls=calls,tokens=sum(tokens) if status!='unavailable' and len(tokens)==calls and None not in tokens else None,seconds=time.monotonic()-start,error=error))
    return {'mode':'ollama_requested' if backend else 'offline','validation':'exact_text_only','rows':rows,'publication_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--ollama',action='store_true'); p.add_argument('--port',type=int,default=11434); p.add_argument('--repeats',type=int,default=1)
    a=p.parse_args(); print(json.dumps(run((lambda m,p,s:chat(m,p,s,a.port)) if a.ollama else None,a.repeats),indent=2))

if __name__=='__main__': main()
