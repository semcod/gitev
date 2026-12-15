"""Bounded local DSL execution on disposable copies, never publication."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
from . import multi_repo, integration
from .four_state import inventory
from .repair_loop import rewrite
from .live import Events
from uriops.refresh import refresh
from uriops.discovery import digest
from uriops.epoch import validate_epoch

OPS = {'refactor.model_repair','observe.scan','observe.baseline','observe.dependency_graph','design.plan_migration','refactor.extract_function','refactor.rewrite_import','registry.regenerate','test.differential'}

_PRIMITIVE_TYPES = frozenset({'str','int','float','bool','bytes','object','list','dict','tuple','set','frozenset','None'})
_SAFE_BUILTINS = frozenset({'len','str','int','float','bool','min','max','sum','sorted','tuple','list','set','frozenset','abs','round','all','any','enumerate','zip','range','isinstance','ord','chr'})
_ALLOWED_BODY_NODES = (
    ast.Return,ast.Assign,ast.AugAssign,ast.If,ast.IfExp,ast.Expr,
    ast.For,ast.Continue,ast.Break,ast.Pass,
    ast.Constant,ast.Name,ast.Load,ast.Store,
    ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,
    ast.Subscript,ast.Slice,ast.Attribute,ast.Call,
    ast.Tuple,ast.List,ast.Set,ast.Dict,
    ast.JoinedStr,ast.FormattedValue,
    ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod,ast.Pow,
    ast.BitAnd,ast.BitOr,ast.BitXor,ast.LShift,ast.RShift,ast.Invert,
    ast.USub,ast.UAdd,ast.Not,ast.And,ast.Or,
    ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE,ast.In,ast.NotIn,ast.Is,ast.IsNot,
    ast.keyword,
)

def _valid_annotation(node):
    if node is None or (isinstance(node, ast.Constant) and node.value is None):
        return True
    if isinstance(node, ast.Name):
        return node.id in _PRIMITIVE_TYPES
    if isinstance(node, ast.Subscript):
        return isinstance(node.value, ast.Name) and node.value.id in _PRIMITIVE_TYPES and _valid_annotation(node.slice)
    if isinstance(node, ast.Tuple):
        return all(_valid_annotation(elt) for elt in node.elts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _valid_annotation(node.left) and _valid_annotation(node.right)
    return False

def _bind_target(target, locals_):
    if isinstance(target, ast.Name):
        if target.id in _SAFE_BUILTINS:
            return False
        locals_.add(target.id)
        return True
    if isinstance(target, (ast.Tuple, ast.List)) and target.elts:
        return all(_bind_target(elt, locals_) for elt in target.elts)
    return False

def move(src, dst, name, *, allow_source_consumer=False):
    # Pure self-contained function extraction; blocks globals, imports, and unsafe calls.
    text=src.read_text(); tree=ast.parse(text)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
    if len(nodes)!=1: raise ValueError('unique top-level function required')
    n=nodes[0]
    params=n.args.posonlyargs+n.args.args+n.args.kwonlyargs
    if n.decorator_list or n.args.defaults or any(n.args.kw_defaults) or n.args.vararg or n.args.kwarg or not _valid_annotation(n.returns) or any(not _valid_annotation(a.annotation) for a in params): raise ValueError('unsupported signature')
    locals_={a.arg for a in params}
    builtin_call_funcs=set()
    for stmt in n.body:
        for x in ast.walk(stmt):
            if not isinstance(x,_ALLOWED_BODY_NODES): raise ValueError('dependency closure not established')
            if isinstance(x,ast.Expr) and not (isinstance(x.value,ast.Constant) and isinstance(x.value.value,str)):
                raise ValueError('dependency closure not established')
            if isinstance(x,ast.Assign):
                for t in x.targets:
                    if not _bind_target(t,locals_): raise ValueError('dependency closure not established')
            elif isinstance(x,ast.For):
                if not _bind_target(x.target,locals_): raise ValueError('dependency closure not established')
            elif isinstance(x,ast.AugAssign):
                if not isinstance(x.target,ast.Name) or x.target.id not in locals_: raise ValueError('dependency closure not established')
            elif isinstance(x,ast.Attribute) and x.attr.startswith('_'):
                raise ValueError('dependency closure not established')
            elif isinstance(x,ast.Call):
                if isinstance(x.func,ast.Name) and x.func.id in _SAFE_BUILTINS:
                    builtin_call_funcs.add(id(x.func))
                elif not (isinstance(x.func,ast.Attribute) and not x.func.attr.startswith('_')):
                    raise ValueError('dependency closure not established')
    for stmt in n.body:
        for x in ast.walk(stmt):
            if isinstance(x,ast.Name) and isinstance(x.ctx,ast.Load) and x.id not in locals_ and id(x) not in builtin_call_funcs:
                raise ValueError('dependency closure not established')
    if not allow_source_consumer and any(isinstance(x,ast.Name) and x.id==name for x in ast.walk(tree)): raise ValueError('source consumer requires explicit migration')
    old=dst.read_text() if dst.exists() else ''
    if any(isinstance(x,(ast.Name,ast.arg)) and getattr(x,'id',getattr(x,'arg',None))==name or isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and x.name==name or isinstance(x,ast.ImportFrom) or isinstance(x,ast.Import) for x in ast.walk(ast.parse(old))): raise ValueError('target collision or imports')
    lines=text.splitlines(keepends=True); code=''.join(lines[n.lineno-1:n.end_lineno]); rest=''.join(lines[:n.lineno-1]+lines[n.end_lineno:]); new=old.rstrip()+'\n\n'+code if old.strip() else code
    ast.parse(rest); ast.parse(new); dst.write_text(new); src.write_text(rest)

def execute(plan, projects, out, image, suite, roots, *, runner=None, repair_imports=(), model_repair_file=None, model_port=11434, urt_state=None, urt_principal=None, urt_factory=None, record_replay=False, engine="docker", cancel_check=None, local_policy=None, authorization_check=None):
    if urt_state is not None and not (urt_principal and urt_principal.strip()): raise ValueError('URTLog principal required')
    out=Path(out).resolve(); steps=plan['steps']; seen=set()
    if plan.get('schema')!='wellmanifest.refactoring/plan/v1' or plan.get('version')!=2 or not steps: raise ValueError('typed plan required')
    for s in steps:
        if s['operation'] not in OPS or s['id'] in seen or not set(s['after'])<=seen: raise ValueError('unsupported operation or DAG')
        seen.add(s['id'])
    if authorization_check is None:
        raise ValueError("authenticated transaction required")
    if local_policy is None:
        raise ValueError("local policy required")
    from .executor_policy import LocalPolicy
    gate = LocalPolicy(local_policy, plan, projects)
    if repair_imports or model_repair_file:
        raise ValueError("implicit repairs denied under local policy")
    model_steps = [s for s in steps if s['operation']=='refactor.model_repair']
    if model_steps:
        if authorization_check is None or len(model_steps)!=1:
            raise ValueError('model repair requires granted transaction and one attempt')
        a = model_steps[0]['arguments']
        if set(a)!= {'project','source'} or '/'.join(Path(a['source']).parts[:2])!=a['project']:
            raise ValueError('invalid model repair scope')
        if model_port != 11434:
            raise ValueError('model repair requires default local endpoint')
    if authorization_check: authorization_check()
    manifest=multi_repo.prepare(projects,out)
    if authorization_check: authorization_check()
    for key, entry in manifest.items():
        if any(inventory(path) != entry['files'] for path in (Path(entry['original']), out/'baseline'/key, out/'candidate'/key)):
            raise ValueError('snapshot drift before execution')
    base=out/'candidate'; events=Events(out/'events.jsonl','refactor-001'); completed=[]; revision=None; dirty=False
    recorder = None
    if record_replay:
        from .historical_replay import Recorder
        recorder = Recorder(out)
    def checkpoint(stage):
        if recorder is not None:
            recorder.capture(stage)
    def file(value):
        p=Path(value); key='/'.join(p.parts[:2]); q=base/p
        if p.is_absolute() or '..' in p.parts or key not in manifest or q.resolve()!=q or q.suffix!='.py' or not q.parent.is_dir(): raise ValueError('invalid candidate path')
        return q
    def reg(): return refresh(base,out/'registry')['revision']
    def verify_epoch():
        if authorization_check: authorization_check()
        if gate is None: return
        for key, entry in manifest.items():
            if inventory(Path(entry["original"])) != entry["files"] or inventory(out/"baseline"/key) != entry["files"]:
                raise ValueError("SOURCE_OR_BASELINE_DRIFT")
        if candidate_inventory() != expected[0]:
            raise ValueError("CANDIDATE_DRIFT")
        if not dirty:
            validate_epoch(json.loads((out/"registry/current.json").read_text()), revision, base)
    def candidate_inventory():
        return {key: inventory(base/key) for key in manifest}
    expected = [candidate_inventory()]
    def probe():
        verify_epoch()
        if cancel_check: cancel_check()
        events.emit('logs','Integration sensors started')
        report=integration.run(out,image,suite,roots,runner=runner,engine=engine)
        verify_epoch()
        events.emit('logs','Integration suite: '+('PASS' if report['suite_passed'] else 'FAIL'))
        return report
    def model_fallback():
        from .model_repair import repair
        gens=gate.model_profile['generators'] if gate is not None and gate.model_profile else None
        attempt=repair(out,model_repair_file,probe,port=model_port,roots=roots,generators=gens)
        result.setdefault("model_attempts",[]).append(attempt)
    result={'status':'blocked','completed':completed,'publication_authorized':False,'execution_authorized':False,'plan_sha256':digest(plan)}
    try:
        checkpoint("initial")
        revision=reg()
        if revision!=plan['registry_revision']: raise ValueError('STALE_REGISTRY')
        for s in steps:
            if cancel_check: cancel_check()
            if gate is not None:
                gate.check(s)
                verify_epoch()
            op=s['operation']; a=s['arguments']; project=a.get('project')
            events.emit('policy',s['id']+' START '+op)
            if project is not None and project not in manifest: raise ValueError('project outside scope')
            if op=='observe.baseline' or op=='test.differential':
                if op=='test.differential' and a['baseline_ref']!='urn:sha256:'+digest(manifest[project]['files']): raise ValueError('baseline reference mismatch')
                if not probe()['suite_passed']:
                    if op != 'test.differential' or not (repair_imports or model_repair_file): raise RuntimeError('integration evidence failed or unavailable')
                    from .repair_integration import repair
                    for mapping in repair_imports:
                        attempt = repair(out, mapping['source'], mapping['old_module'], mapping['new_module'], probe)
                        result.setdefault('repair_attempts', []).append(attempt)
                        if attempt['status'] == 'sandbox_repaired': break
                    if model_repair_file and not result.get("model_attempts") and not probe()["suite_passed"]: model_fallback()
                    revision = reg()
                    if not probe()['suite_passed']: raise RuntimeError('integration evidence failed or unavailable')
            elif op=='registry.regenerate': revision=reg(); dirty=False
            elif op=='refactor.model_repair':
                if dirty: raise ValueError('registry refresh required')
                src=file(a['source'])
                from .model_repair import repair
                before=candidate_inventory()
                def repair_probe():
                    current=candidate_inventory()
                    for key in before:
                        old=dict(before[key]); new=dict(current[key])
                        if key==project:
                            rel=str(src.relative_to(base/key))
                            old.pop(rel,None); new.pop(rel,None)
                        if old!=new: raise ValueError('repair scope drift')
                    expected[0]=current
                    return probe()
                dirty=True
                gens=gate.model_profile['generators'] if gate is not None and gate.model_profile else None
                attempt=repair(out,a['source'],repair_probe,port=model_port,roots=roots,generators=gens)
                result.setdefault('model_attempts',[]).append(attempt)
                if attempt['status']!='sandbox_repaired': raise RuntimeError('authorized repair failed')
                expected[0]=candidate_inventory(); revision=reg(); dirty=False
            elif op.startswith('refactor.'):
                if dirty: raise ValueError('registry refresh required')
                if reg()!=revision: raise ValueError('workspace drift')
                src=file(a['source'])
                if op=='refactor.extract_function':
                    dst=file(a['target'])
                    if src==dst: raise ValueError('same file')
                    move(src,dst,a['symbol'],allow_source_consumer=bool(a.get('allow_source_consumer',False)))
                else:
                    text,count=rewrite(src.read_text(),a['old_module'],a['new_module'],symbol=a.get('symbol'))
                    if not count: raise ValueError('no matching import')
                    src.write_text(text)
                dirty=True
                expected[0] = candidate_inventory()
                events.emit('architecture',s['id']+' '+op,kind='SYMBOL_EXTRACTED' if op.endswith('extract_function') else 'IMPORT_REWRITTEN')
                # Record intermediate regressions; consumers may be repaired by subsequent steps.
                probe()
            elif op=='design.plan_migration' and a['target_project'] not in manifest: raise ValueError('target outside scope')
            completed.append(s['id'])
            events.emit('policy',s['id']+' COMPLETE '+op)
            checkpoint(s['id']+' COMPLETE '+op)
        if dirty: raise RuntimeError('registry refresh required')
        final = probe()
        if not final['suite_passed'] and (repair_imports or model_repair_file):
            from .repair_integration import repair
            result['repair_attempts'] = []
            for mapping in repair_imports:
                attempt = repair(out, mapping['source'], mapping['old_module'], mapping['new_module'], probe)
                result['repair_attempts'].append(attempt)
                if attempt['status'] == 'sandbox_repaired': break
            if model_repair_file and not result.get("model_attempts") and not probe()["suite_passed"]: model_fallback()
            revision = reg()
            final = probe()
        if not final['suite_passed']: raise RuntimeError('final qualification failed')
        if cancel_check: cancel_check()
        verify_epoch()
        result['status']='sandbox_candidate'; result['registry_revision']=revision
    except Exception as exc:
        result['error']=str(exc); multi_repo.rollback(out); result['status']='rolled_back'
        result['registry_revision']=reg()
    events.emit('logs','Execution status: '+result['status'])
    (out/'recipe-execution.json').write_text(json.dumps(result,indent=2))
    if urt_state is not None:
        from .learning_receipt import observe_execution
        receipt = observe_execution(result, urt_state, urt_principal, factory=urt_factory, ledger=out/"learning-delivery.sqlite")
        events.emit('logs','URTLog delivery: '+str(receipt.get('status','unknown')))
        (out/'learning-receipt.json').write_text(json.dumps(receipt,indent=2))
    checkpoint(result['status'])
    return result

def main():
    from .sandbox_transaction import execute_granted
    from .grant_files import load_credentials
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('plan','projects','out','image','suite','roots'): p.add_argument('--'+k,required=True)
    p.add_argument('--grant',required=True); p.add_argument('--trust-file',required=True); p.add_argument('--secure-state',required=True); p.add_argument('--local-policy',required=True); p.add_argument('--sandbox-only',action='store_true',required=True)
    p.add_argument('--record-replay',action='store_true'); p.add_argument('--urt-state'); p.add_argument('--urt-principal'); p.add_argument('--model-repair-file'); p.add_argument('--model-port',type=int,default=11434); p.add_argument('--repair-imports'); a=p.parse_args(); load=lambda p:json.loads(Path(p).read_text()); r=execute_granted(load(a.plan),load(a.projects),a.out,a.image,a.suite,load(a.roots),repair_imports=load(a.repair_imports) if a.repair_imports else (),model_repair_file=a.model_repair_file,model_port=a.model_port,urt_state=a.urt_state,urt_principal=a.urt_principal,record_replay=a.record_replay,policy=load(a.local_policy),**load_credentials(a.grant,a.trust_file,a.secure_state)); print(json.dumps(r,indent=2)); return 0 if r['status']=='sandbox_candidate' else 1
