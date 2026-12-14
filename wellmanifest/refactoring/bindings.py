"""Inert URI binding compiler. External approval is required; no dispatch."""
import json
from registry_compiler import digest
from contracts import validate_args


def bind(registry, plan, approvals, current_revision):
    body = {k:v for k,v in registry.items() if k != 'revision'}
    if digest(body) != current_revision or registry['revision'] != current_revision or plan['registry_revision'] != current_revision:
        raise ValueError('STALE_REGISTRY')
    if plan['version'] != 2:
        raise ValueError('TYPED_PLAN_REQUIRED')
    providers = {p['uri']:p for p in registry['discovered_providers']}
    operations = {o['operation']:o for o in registry['operations']}
    rows = []
    seen = set()
    for step in plan['steps']:
        sid, op = step['id'], step['operation']
        if sid in seen or not set(step['after']) <= seen:
            raise ValueError('INVALID_DAG')
        seen.add(sid)
        args = validate_args(op, step['arguments'])
        contract = digest(operations[op])
        approval = approvals.get(op)
        row = {'step':sid,'operation':op,'after':step['after'],'arguments_sha256':digest(args),'contract_sha256':contract,'status':'UNBOUND','execution_authorized':False}
        if approval is not None:
            provider = providers.get(approval.get('uri'))
            if not provider or approval.get('revision') != current_revision or approval.get('contract_sha256') != contract or approval.get('provider_sha256') != digest(provider):
                raise ValueError('INVALID_BINDING')
            if not isinstance(approval.get('evidence_ref'),str) or not approval['evidence_ref'].startswith('urn:'):
                raise ValueError('MISSING_EVIDENCE_REF')
            row.update(uri=provider['uri'], provider_scope=provider['scope'], evidence_ref=approval['evidence_ref'], status='PROPOSED_BINDING')
        rows.append(row)
    result={'schema':'wellmanifest.refactoring.binding-preview/v1','registry_revision':current_revision,'plan_sha256':digest(plan),'steps':rows,'execution_authorized':False,'evidence_verified':False}
    return result | {'binding_sha256':digest(result)}


def receipt_projection(binding, step_id, receipt):
    """Project PLAN/LOG references only, never infer successful execution."""
    if digest({k:v for k,v in binding.items() if k!='binding_sha256'}) != binding['binding_sha256']:
        raise ValueError('CORRUPT_BINDING')
    step = next((s for s in binding['steps'] if s['step']==step_id),None)
    if not step or step['status']!='PROPOSED_BINDING': raise ValueError('UNBOUND_STEP')
    if receipt.get('binding_sha256')!=binding['binding_sha256'] or receipt.get('step')!=step_id or receipt.get('uri')!=step['uri']:
        raise ValueError('RECEIPT_MISMATCH')
    for key in ('plan_event_id','log_event_id'):
        if not isinstance(receipt.get(key),str) or not receipt[key].strip(): raise ValueError('MISSING_RECEIPT')
    return {'panel':'policy','message':'PLAN/LOG references received; not verified','step':step_id,'plan_event_id':receipt['plan_event_id'],'log_event_id':receipt['log_event_id'],'execution_authorized':False,'verified':False}
