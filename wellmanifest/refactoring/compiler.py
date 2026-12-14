"""Inert line-oriented DSL compiler. Never executes operations."""
import json, re, shlex, argparse, hashlib
from reference import CATALOG

IDENT = r'[A-Za-z][A-Za-z0-9_-]*'
SCOPE = r'scope://[A-Za-z0-9.-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){0,2}'

def compile_plan(source):
    plan = {'schema':'wellmanifest.refactoring/plan/v1','steps':[], 'execution_authorized':False}
    seen=set(); ended=False
    for number,line in enumerate(source.splitlines(),1):
        try:
            tokens=shlex.split(line,comments=True)
            if not tokens: continue
            if ended: raise ValueError('content after END')
            key,*args=tokens
            if not plan.get('name') and key!='REFACTOR': raise ValueError('expected REFACTOR')
            if key=='REFACTOR' and len(args)==1 and re.fullmatch(IDENT,args[0]) and 'name' not in plan:
                plan['name']=args[0]
            elif key=='VERSION' and args in (['1'],['2']) and 'version' not in plan: plan['version']=int(args[0])
            elif key=='SCOPE' and len(args)==1 and re.fullmatch(SCOPE,args[0]) and not any(p in ('.','..') for p in args[0].split('/')) and 'scope' not in plan: plan['scope']=args[0]
            elif key=='REGISTRY' and len(args)==1 and re.fullmatch('[a-f0-9]{64}',args[0]) and 'registry_revision' not in plan: plan['registry_revision']=args[0]
            elif key=='STEP' and len(args)>=2:
                sid,op,*tail=args
                if not re.fullmatch(IDENT,sid) or sid in seen: raise ValueError('invalid or duplicate step')
                if op not in CATALOG: raise ValueError('unknown operation')
                deps=[]; params=None
                if plan.get('version')==2:
                    if len(tail)<2 or tail[0]!='WITH': raise ValueError('expected WITH JSON')
                    from contracts import validate_args
                    def unique(pairs):
                        result={}
                        for k,v in pairs:
                            if k in result: raise ValueError('duplicate argument')
                            result[k]=v
                        return result
                    params=validate_args(op,json.loads(tail[1],object_pairs_hook=unique)); tail=tail[2:]
                if tail:
                    if len(tail)!=2 or tail[0]!='AFTER': raise ValueError('expected AFTER step,step')
                    deps=tail[1].split(',')
                    if len(set(deps))!=len(deps) or not set(deps)<=seen: raise ValueError('unknown, forward or duplicate dependency')
                plan['steps'].append({'id':sid,'operation':op,'after':deps,'execution_authorized':False}); seen.add(sid)
                if params is not None: plan['steps'][-1]['arguments']=params
            elif key=='END' and not args: ended=True
            else: raise ValueError('invalid or duplicate directive')
        except ValueError as exc: raise ValueError(f'line {number}: {exc}') from exc
    if not ended or not all(k in plan for k in ('name','version','scope','registry_revision')) or not seen: raise ValueError('incomplete plan')
    if plan['version']==2 and any('arguments' not in s for s in plan['steps']): raise ValueError('missing typed arguments')
    plan['source_sha256']=hashlib.sha256(source.encode()).hexdigest()
    return plan

def menu(plan, completed, available, revision):
    """Projection only: available is supplied by external qualification/policy gate."""
    if revision!=plan['registry_revision']: raise ValueError('STALE_REGISTRY')
    known={s['id'] for s in plan['steps']}
    if not set(completed)<=known: raise ValueError('UNKNOWN_COMPLETED_STEP')
    rows=[s for s in plan['steps'] if s['id'] not in completed and set(s['after'])<=set(completed) and s['operation'] in available][:4]
    choices=[str(i) for i in range(len(rows))]+['STOP']
    return {'candidates':rows,'grammar':'root ::= '+' | '.join(json.dumps(x) for x in choices),'execution_authorized':False}

def main():
    p=argparse.ArgumentParser(); p.add_argument('source'); a=p.parse_args()
    from pathlib import Path
    print(json.dumps(compile_plan(Path(a.source).read_text()),indent=2))
if __name__=='__main__': main()
