"""Deterministic, inert recipe expansion; no filesystem or runtime effects."""
import argparse
import hashlib
import json
from pathlib import Path
from compiler import compile_plan
from contracts import validate_args, valid


def expand(spec):
    fields = {'name','scope','registry_revision','source','target','symbol','baseline_ref','consumers'}
    if not isinstance(spec, dict) or set(spec) != fields:
        raise ValueError('RECIPE_FIELDS_MISMATCH')
    source, target = spec['source'], spec['target']
    validate_args('refactor.extract_function', {'source':source,'target':target,'symbol':spec['symbol']})
    src, dst = ('/'.join(p.split('/')[:2]) for p in (source,target))
    if src == dst: raise ValueError('CROSS_REPOSITORY_REQUIRED')
    if spec['scope'] != 'scope://github.com/'+src: raise ValueError('SOURCE_SCOPE_MISMATCH')
    consumers = spec['consumers']
    if not isinstance(consumers,list) or len(consumers)>100: raise ValueError('INVALID_CONSUMERS')
    lines = ['REFACTOR '+spec['name'], 'VERSION 2', 'SCOPE '+spec['scope'], 'REGISTRY '+spec['registry_revision']]
    # Header values must not inject directives.
    if any('\n' in x or '\r' in x for x in lines): raise ValueError('INVALID_HEADER')
    import shlex
    def step(sid, op, args, deps=()):
        validate_args(op,args)
        lines.append(f'STEP {sid} {op} WITH '+shlex.quote(json.dumps(args,sort_keys=True)) + (' AFTER '+','.join(deps) if deps else ''))
    step('scan','observe.scan',{'project':src})
    step('graph','observe.dependency_graph',{'project':src},['scan'])
    step('baseline','observe.baseline',{'project':src},['scan'])
    step('design','design.plan_migration',{'project':src,'target_project':dst},['graph','baseline'])
    step('extract','refactor.extract_function',{'source':source,'target':target,'symbol':spec['symbol']},['design'])
    previous='extract'; projects={src,dst}; seen=set()
    for i, args in enumerate(consumers):
        validate_args('refactor.rewrite_import',args)
        key=tuple(args[k] for k in ('source','old_module','new_module'))
        if key in seen: raise ValueError('DUPLICATE_CONSUMER')
        seen.add(key); projects.add('/'.join(args['source'].split('/')[:2]))
        sid=f'import{i}'; step(sid,'refactor.rewrite_import',args,[previous]); previous=sid
    # Refresh before any subsequent decision; old epoch cannot authorize further steps.
    for i, project in enumerate(sorted(projects)):
        sid=f'refresh{i}'; step(sid,'registry.regenerate',{'project':project},[previous]); previous=sid
    # The source baseline cannot be assumed valid for the target or other consumers.
    step('differential','test.differential',{'project':src,'baseline_ref':spec['baseline_ref']},[previous])
    dsl='\n'.join(lines+['END',''])
    plan=compile_plan(dsl)
    plan['recipe']='extract-symbol/v1'
    plan['recipe_sha256']=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    plan['required_scopes']=['scope://github.com/'+p for p in sorted(projects)]
    plan['promotion_blockers']=['independent_target_and_consumer_validation','verified_baseline_binding','scope_authority','epoch_rebinding_after_mutation']
    plan['refresh_after_steps']=[s['id'] for s in plan['steps'] if s['operation'].startswith('refactor.')]
    plan['execution_authorized']=False
    return dsl,plan

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('spec'); p.add_argument('--dsl',action='store_true'); a=p.parse_args()
    dsl,plan=expand(json.loads(Path(a.spec).read_text()))
    print(dsl if a.dsl else json.dumps(plan,indent=2))
