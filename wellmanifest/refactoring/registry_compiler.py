"""Deterministic draft registry projection. Discovery is not qualification."""
import argparse
import hashlib
import json
from pathlib import Path
from contracts import FIELDS
from conditions import requirements

ROOT = Path(__file__).resolve().parent

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def compile_registry(discovery=None):
    discovery = discovery if discovery is not None else {'records': [], 'errors': []}
    if discovery.get('errors'): raise ValueError('DISCOVERY_INCOMPLETE')
    records = discovery['records']
    if not isinstance(records, list): raise ValueError('INVALID_DISCOVERY')
    uris = [r['uri'] for r in records]
    if len(set(uris)) != len(uris): raise ValueError('DUPLICATE_URI')
    rows = []
    for op in sorted(json.loads((ROOT/'catalog.json').read_text()), key=lambda x:x['id']):
        name = op['id']
        rows.append({'operation':name, 'intent_uri':'urn:wellmanifest:refactoring:'+name, 'effects':op['effects'], 'contract_defined':name in FIELDS, 'arguments':list(FIELDS.get(name,())), 'conditions':requirements(name) if name in FIELDS else None, 'providers':[], 'execution_allowed':False})
    inputs = {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ('catalog.json','contracts.py','conditions.py','recipes.py','policies/refactoring.policy','registry_compiler.py')}
    # Never infer operation bindings from CLI names. Preserve discovery separately.
    candidates = [{k:r[k] for k in ('uri','scope','kind','label','manifest','source_sha256')} | {'execution_allowed':False} for r in sorted(records,key=lambda r:r['uri'])]
    body = {'schema':'wellmanifest.refactoring.registry-preview/v1','inputs':inputs,'operations':rows,'discovered_providers':candidates,'execution_authorized':False}
    return body | {'revision':digest(body)}

def project(registry, revision, operations):
    body={k:v for k,v in registry.items() if k!='revision'}
    if digest(body)!=registry['revision'] or revision!=registry['revision']: raise ValueError('STALE_OR_CORRUPT_REGISTRY')
    wanted=set(operations)
    rows=[r for r in registry['operations'] if r['operation'] in wanted and r['contract_defined']][:4]
    # Advisory only; no provider has been qualified.
    menu=[{'id':i,'operation':r['operation']} for i,r in enumerate(rows)]
    toon='operations[%d]{id,operation}:\n'%len(menu)+''.join(f"  {r['id']},{r['operation']}\n" for r in menu)
    grammar='root ::= '+' | '.join(json.dumps(str(r['id'])) for r in menu)+' | "STOP"' if menu else 'root ::= "STOP"'
    return {'revision':revision,'candidates':menu,'toon':toon,'grammar':grammar,'execution_authorized':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--discovery'); a=p.parse_args()
    print(json.dumps(compile_registry(json.loads(Path(a.discovery).read_text()) if a.discovery else None),indent=2))
