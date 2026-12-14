"""Generate inert typed extraction plans from partition hypotheses."""
import argparse
import hashlib
import json
import re
import shlex
from pathlib import Path


def generate(report, index, target, revision, baselines, consumers=()):
    if not re.fullmatch(r'[a-f0-9]{64}', revision):
        raise ValueError('invalid registry revision')
    def path(value, count):
        if not isinstance(value, str) or len(value.split('/')) < count or any(p in ('', '.', '..') or not re.fullmatch(r'[A-Za-z0-9_.-]+', p) for p in value.split('/')):
            raise ValueError('invalid path')
        return value
    path(target, 3)
    dst = '/'.join(target.split('/')[:2])
    candidate = report['candidates'][index]
    if candidate['status'] != 'review_hypothesis' or not candidate['entities']:
        raise ValueError('invalid hypothesis')
    entities = sorted(set(candidate['entities']))
    if len(entities) != len(candidate['entities']):
        raise ValueError('duplicate entity')
    symbols = []
    for entity in entities:
        source, symbol = entity.split('::')
        path(source, 3)
        if not source.endswith('.py') or not symbol.isidentifier() or not symbol.isascii():
            raise ValueError('only top-level Python symbol candidates supported')
        symbols.append((source, symbol))
    projects = {'/'.join(s.split('/')[:2]) for s, _ in symbols}
    if len(projects) != 1 or dst in projects or len({s for _, s in symbols}) != len(symbols):
        raise ValueError('ambiguous extraction')
    src = next(iter(projects))
    projects.add(dst)
    for c in consumers:
        if set(c) != {'source','old_module','new_module'}:
            raise ValueError('invalid consumer')
        path(c['source'], 3)
        for k in ('old_module','new_module'):
            if not all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', x) for x in c[k].split('.')):
                raise ValueError('invalid module')
        projects.add('/'.join(c['source'].split('/')[:2]))
    if set(baselines) != projects or any(not re.fullmatch(r'urn:sha256:[a-f0-9]{64}', v) for v in baselines.values()):
        raise ValueError('baseline references required for every project')
    lines = ['REFACTOR ExtractComponent','VERSION 2','SCOPE scope://github.com/'+src,'REGISTRY '+revision]
    previous = None
    mutations = []
    def step(op, args):
        nonlocal previous
        sid = 's'+str(len(lines)-4)
        lines.append(f'STEP {sid} {op} WITH '+shlex.quote(json.dumps(args,sort_keys=True))+(' AFTER '+previous if previous else ''))
        previous = sid
        if op.startswith('refactor.'):
            mutations.append(sid)
    for project in sorted(projects):
        step('observe.scan', {'project':project})
        step('observe.baseline', {'project':project})
        step('observe.dependency_graph', {'project':project})
    step('design.plan_migration', {'project':src,'target_project':dst})
    for source,symbol in symbols:
        step('refactor.extract_function', {'source':source,'target':target,'symbol':symbol})
        for project in (src,dst): step('registry.regenerate', {'project':project})
    for c in sorted(consumers,key=lambda x:json.dumps(x,sort_keys=True)):
        step('refactor.rewrite_import',c)
        step('registry.regenerate',{'project':'/'.join(c['source'].split('/')[:2])})
    for project in sorted(projects):
        step('test.differential',{'project':project,'baseline_ref':baselines[project]})
    dsl='\n'.join(lines+['END',''])
    return {'dsl':dsl,'dsl_sha256':hashlib.sha256(dsl.encode()).hexdigest(),'snapshot_id':report['snapshot_id'],'required_scopes':['scope://github.com/'+p for p in sorted(projects)],'refresh_after_steps':mutations,'blockers':['verify_graph_freshness','verify_symbol_kind_and_dependency_closure','prepare_target_package','discover_all_consumers','verify_baseline_bindings','cross_repository_integration','policy_and_authority','rebind_epoch_after_mutation'],'execution_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path,required=True); p.add_argument('--spec',type=Path,required=True); p.add_argument('--dsl',action='store_true')
    a=p.parse_args(); result=generate(json.loads(a.report.read_text()),**json.loads(a.spec.read_text()))
    print(result['dsl'] if a.dsl else json.dumps(result,indent=2))

if __name__=='__main__': main()
