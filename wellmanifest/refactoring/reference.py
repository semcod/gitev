"""Inert reference gate; evidence flags are claims, not attestations."""
import json, re, sys
from pathlib import Path
CATALOG = {x['id'] for x in json.loads(Path(__file__).with_name('catalog.json').read_text())}
KEYS = ('static_ready','baseline_ready','dynamic_verified','contract_verified','epoch_current')
def evaluate(plan):
    errors=[]
    if plan.get('operation') not in CATALOG: errors.append('UNKNOWN_OPERATION')
    if not re.fullmatch(r'scope://[A-Za-z0-9.-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+){0,2}',str(plan.get('scope',''))): errors.append('INVALID_SCOPE')
    if not re.fullmatch('[a-f0-9]{64}',str(plan.get('registry_revision',''))): errors.append('INVALID_REVISION')
    evidence=plan.get('evidence',{})
    for key in KEYS:
        if not isinstance(evidence,dict) or evidence.get(key) is not True: errors.append(key.upper())
    return {'status':'BLOCKED' if errors else 'ELIGIBLE_FOR_AUTHORITY_REVIEW','errors':errors,'execution_authorized':False,'evidence_verified':False}
if __name__=='__main__': print(json.dumps(evaluate(json.loads(Path(sys.argv[1]).read_text())),indent=2))
