"""Read-only URI dispatcher; no execution authority is conferred."""
import hashlib,json,re,unicodedata
from urllib.parse import urlsplit,parse_qsl
from . import plan

ACTIONS={'uriops://git/plan': {'source':'string','target':'string','paths':'array'}, 'uriops://registry/list': {}}

def manifest():
    return [{'uri':uri,'inputSchema':{'type':'object','properties':{k:({'type':'array','items':{'type':'string'},'minItems':1} if v=='array' else {'type':v,'minLength':1}) for k,v in fields.items()},'required':list(fields),'additionalProperties':False},'effect':'read_only'} for uri,fields in ACTIONS.items()]

def dispatch(uri,params=None):
    if not isinstance(uri,str) or uri not in ACTIONS: raise ValueError('unregistered action URI')
    params={} if params is None else params
    fields=ACTIONS[uri]
    if not isinstance(params,dict) or set(params)!=set(fields): raise ValueError('invalid parameters')
    for k,t in fields.items():
        v=params[k]
        if t=='string' and (not isinstance(v,str) or not v or '\x00' in v): raise ValueError(k)
        if t=='array' and (not isinstance(v,list) or not v or not all(isinstance(x,str) and x and '\x00' not in x for x in v)): raise ValueError(k)
    result=manifest() if uri.endswith('/list') else plan(**params)
    digest=hashlib.sha256(json.dumps([uri,params,result],sort_keys=True).encode()).hexdigest()
    return {'receipt_urn':'urn:uriops:receipt:'+digest,'action_uri':uri,'status':'PLANNED' if uri.endswith('/plan') else 'OK','dry_run':True,'authorized':False,'result':result}

def translate(text):
    normalized=' '.join(unicodedata.normalize('NFKD',text.casefold()).encode('ascii','ignore').decode().split())
    if normalized in ('list operations','show registry','pokaz rejestr','lista operacji'): return 'uriops://registry/list'
    return None

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('uri'); p.add_argument('--params',default='{}'); p.add_argument('--dry-run',action='store_true'); a=p.parse_args()
    print(json.dumps(dispatch(a.uri,json.loads(a.params)),indent=2))

def dispatch_logged(uri, params, *, state, principal, client_factory=None):
    from .telemetry import record_call
    routes={'uriops://git/plan':'proc://uriops/git/plan/v1','uriops://registry/list':'proc://uriops/registry/list/v1'}
    if uri not in routes: raise ValueError('unregistered action URI')
    return record_call(state,routes[uri],params,lambda:dispatch(uri,params),principal=principal,client_factory=client_factory)
