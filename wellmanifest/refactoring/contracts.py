"""Draft typed contracts. No execution or authority is granted."""
import json, re, hashlib
from pathlib import Path, PurePosixPath
from reference import CATALOG

FIELDS = {
 'refactor.model_repair': ('project','source'),
 'refactor.remove_duplication': ('source','target','symbol','target_symbol','evidence_ref'),
 'refactor.replace_algorithm': ('source','target','symbol','target_symbol','evidence_ref'),
 'refactor.introduce_adapter': ('source','target','symbol','target_symbol','evidence_ref'),
 'maintenance.update_dependency': ('project','dependency','version_pin'),
 'test.contract': ('project','contract_ref'),
 'test.property': ('project','suite_ref'),
 'observe.trace': ('project','suite_ref'),
 'recovery.rollback': ('project','snapshot_ref'),
 'refactor.extract_function': ('source','target','symbol'),
 'refactor.move_symbol': ('source','target','symbol'),
 'refactor.move_file': ('source','target'),
 'refactor.rename_file': ('source','target'),
 'refactor.rename_symbol': ('source','symbol','new_name'),
 'refactor.rewrite_import': ('source','old_module','new_module'),
 'observe.scan': ('project',),
 'observe.dependency_graph': ('project',),
 'observe.baseline': ('project',),
 'test.differential': ('project','baseline_ref'),
 'registry.regenerate': ('project',),
 'design.plan_migration': ('project','target_project'),
}

def valid(key, value):
    if not isinstance(value,str) or not value or len(value)>1024 or any(ord(c)<32 for c in value): return False
    if key in ('source','target','project','target_project'):
        return not value.startswith('/') and '\\' not in value and all(p not in ('','.','..') for p in value.split('/')) and len(value.split('/')) >= (3 if key in ('source','target') else 2) and all(re.fullmatch(r'[A-Za-z0-9_.-]+',p) for p in value.split('/'))
    if key in ('baseline_ref','evidence_ref','contract_ref','suite_ref','snapshot_ref'): return bool(re.fullmatch(r'urn:sha256:[a-f0-9]{64}',value))
    if key=='dependency': return bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',value))
    if key=='version_pin': return bool(re.fullmatch(r'==[0-9]+(?:\.[0-9]+)*(?:(?:a|b|rc|\.post|\.dev)[0-9]+)?',value))
    return bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*',value))

def validate_args(operation,args):
    if operation not in FIELDS: raise ValueError('CONTRACT_UNDEFINED')
    if not isinstance(args,dict) or set(args)!=set(FIELDS[operation]): raise ValueError('ARGUMENT_FIELDS_MISMATCH')
    for key,value in args.items():
        if not valid(key,value): raise ValueError('INVALID_ARGUMENT: '+key)
    if 'source' in args and args.get('target')==args['source']: raise ValueError('IDENTICAL_TARGET')
    if operation == "refactor.model_repair" and ("/".join(args["source"].split("/")[:2]) != args["project"] or not args["source"].endswith(".py")): raise ValueError("INVALID_REPAIR_SCOPE")
    return args

def compile_typed(source):
    from compiler import compile_plan
    plan=compile_plan(source)
    if plan['version']!=2: raise ValueError('TYPED_VERSION_REQUIRED')
    return plan

def projections():
    return [{'operation':op,'status':'draft' if op in FIELDS else 'undefined','required':list(FIELDS.get(op,())), 'execution_allowed':False} for op in sorted(CATALOG)]

if __name__=='__main__': print(json.dumps(projections(),indent=2))
