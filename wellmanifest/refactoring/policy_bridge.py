"""Read-only adapter to the upstream Policy DSL parser; no effect authority."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

FIELDS = {'STATIC_READY','BASELINE_READY','DYNAMIC_VERIFIED','CONTRACT_VERIFIED','EPOCH_CURRENT'}

def expression(node, facts):
    kind = node['node']
    if kind == 'literal' and type(node['value']) is bool: return node['value']
    if kind == 'symbol': return facts[node['name']]
    if kind == 'binary':
        a, b = expression(node['left'], facts), expression(node['right'], facts)
        op = node['operator']
        if op == '=': return a == b
        if op == 'AND': return a and b
        if op == 'OR': return a or b
    raise ValueError('UNSUPPORTED_EXPRESSION')

def evaluate(ir, facts):
    if set(facts) != FIELDS or any(type(v) is not bool for v in facts.values()): raise ValueError('INVALID_FACTS')
    if ir.get('bindings') or ir.get('assertions') or ir.get('templates'): raise ValueError('UNSUPPORTED_PROFILE')
    matched, records, forbidden = [], [], False
    for rule in ir['rules']:
        if not expression(rule['condition'], facts): continue
        matched.append(rule['id'])
        for action in rule['actions']:
            if action.get('guard') is not None: raise ValueError('UNSUPPORTED_GUARD')
            op, payload = action['opcode'], action['payload']
            if op == 'RECORD' and payload['node']=='sequence':
                key, value = payload['items']
                if key != {'node':'symbol','name':'PROPOSAL_STATUS'} or value.get('node')!='literal' or value.get('value') not in ('BLOCKED','ELIGIBLE_FOR_AUTHORITY_REVIEW'): raise ValueError('UNSUPPORTED_RECORD')
                records.append(value['value'])
            elif op == 'FORBID' and payload.get('node')=='symbol' and payload.get('name')=='PROMOTE_CANDIDATE': forbidden=True
            else: raise ValueError('UNSUPPORTED_ACTION')
    eligible = bool(records) and set(records)=={'ELIGIBLE_FOR_AUTHORITY_REVIEW'} and not forbidden and all(facts.values())
    return {'status':'ELIGIBLE_FOR_AUTHORITY_REVIEW' if eligible else 'BLOCKED','matched_rules':matched,'evidence_verified':False,'execution_authorized':False}

def run(checker, policy, facts, expected_sha256):
    checker=Path(checker); raw=checker.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected_sha256: raise ValueError('CHECKER_DIGEST_MISMATCH')
    spec=importlib.util.spec_from_file_location('upstream_policy_checker',checker)
    module=importlib.util.module_from_spec(spec); sys.modules[spec.name]=module; spec.loader.exec_module(module)
    source=Path(policy).read_text(encoding='utf-8')
    result=evaluate(module.parse(source),facts)
    return {**result,'policy_sha256':hashlib.sha256(source.encode()).hexdigest(),'checker_sha256':expected_sha256}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--checker',required=True); p.add_argument('--checker-sha256',required=True); p.add_argument('--facts',required=True); p.add_argument('--policy',default=str(Path(__file__).parent/'policies/refactoring.policy')); a=p.parse_args()
    print(json.dumps(run(a.checker,a.policy,json.loads(Path(a.facts).read_text()),a.checker_sha256),indent=2))
