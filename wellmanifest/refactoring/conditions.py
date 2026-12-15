"""Inert evidence requirements for typed plans; never grants authority."""
from contracts import validate_args
from compiler import menu

MUTATIONS = {'refactor.extract_function','refactor.move_symbol','refactor.move_file','refactor.rename_file','refactor.rename_symbol','refactor.rewrite_import'}

CONSOLIDATION = {"refactor.remove_duplication", "refactor.replace_algorithm", "refactor.introduce_adapter", "maintenance.update_dependency"}

def requirements(operation):
    if operation == "refactor.model_repair":
        return {"pre":["scope_checked","baseline_captured","sandbox_ready","registry_current","model_authorized"],"post":["syntax_valid","effect_observed","registry_refreshed"],"preserve":["public_contract","observable_behavior"]}
    if operation in CONSOLIDATION:
        return {"pre":["scope_checked","baseline_captured","dependencies_checked","sandbox_ready","contract_checked","behavior_checked","license_checked","registry_current"], "post":["syntax_valid","effect_observed","registry_refreshed"], "preserve":["public_contract","observable_behavior"]}
    if operation == "recovery.rollback":
        return {"pre":["scope_checked","snapshot_verified","sandbox_ready"],"post":["restore_verified","registry_refreshed"],"preserve":[]}
    if operation in MUTATIONS:
        return {'pre':['scope_checked','baseline_captured','dependencies_checked','sandbox_ready'], 'post':['syntax_valid','effect_observed'], 'preserve':['public_contract','observable_behavior']}
    return {'pre':['scope_checked'], 'post':['result_observed'], 'preserve':[]}

def check(step, evidence, revision, phase='pre'):
    if phase not in ('pre','post','preserve'): raise ValueError('INVALID_PHASE')
    validate_args(step['operation'],step['arguments'])
    required=requirements(step['operation'])[phase]
    missing=[]
    for key in required:
        record=evidence.get(key,{})
        if not isinstance(record,dict) or record.get('status')!='PASS' or record.get('revision')!=revision or record.get('step')!=step['id'] or not isinstance(record.get('ref'),str) or not record['ref'].startswith('urn:'):
            missing.append(key)
    return {'status':'BLOCKED' if missing else 'CLAIMS_COMPLETE','missing':missing,'evidence_verified':False,'execution_authorized':False}

def project(plan,completed,available,revision,evidence):
    # Filter before limiting the menu to four candidates.
    if revision!=plan['registry_revision']: raise ValueError('STALE_REGISTRY')
    eligible=[s for s in plan['steps'] if s['operation'] in available and check(s,evidence.get(s['id'],{}),revision)['status']=='CLAIMS_COMPLETE']
    filtered={**plan,'steps':[s for s in plan['steps'] if s in eligible or s['id'] in completed]}
    return menu(filtered,completed,available,revision)
