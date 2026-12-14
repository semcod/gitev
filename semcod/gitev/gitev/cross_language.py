"""Advisory JSON contract comparison for trusted local executables."""
import argparse
import json
import subprocess
import time
from jsonschema import Draft202012Validator
from .fingerprints import digest_json_strict


def compare(contract, cases, left, right, *, trusted_local=False, timeout=5):
    if not trusted_local:
        raise ValueError('trusted local execution required')
    if not cases or len(cases)>100 or not 0 < timeout <= 60:
        raise ValueError('invalid case count or timeout')
    for cmd in (left,right):
        if not isinstance(cmd,list) or not cmd or not all(isinstance(x,str) and x for x in cmd):
            raise ValueError('expected argv array')
    validators=[]
    for key in ('input','output'):
        schema=contract[key]
        Draft202012Validator.check_schema(schema)
        # No external reference resolution.
        def check(v):
            if isinstance(v,dict):
                if any(k in v for k in ('$ref','$dynamicRef','$id')):
                    raise ValueError('schema references unsupported')
                for x in v.values(): check(x)
            elif isinstance(v,list):
                for x in v: check(x)
        check(schema)
        validators.append(Draft202012Validator(schema))
    inp,out=validators
    ids=set()
    for case in cases:
        cid=case['id']
        if not isinstance(cid,str) or not cid or cid in ids: raise ValueError('invalid case id')
        ids.add(cid); inp.validate(case['input'])
        digest_json_strict(case['input'])
    def run(cmd,value):
        start=time.monotonic()
        try:
            p=subprocess.run(cmd,input=json.dumps(value,allow_nan=False),text=True,capture_output=True,timeout=timeout,check=True)
            if len(p.stdout)>1048576: raise ValueError('output too large')
            result=json.loads(p.stdout); out.validate(result)
            return dict(status='ok',sha256=digest_json_strict(result),elapsed_ms=round((time.monotonic()-start)*1000,3))
        except Exception as exc:
            return dict(status='unknown',reason=type(exc).__name__)
    rows=[]
    for case in cases:
        a,b=run(left,case['input']),run(right,case['input'])
        status='unknown' if a['status']!='ok' or b['status']!='ok' else ('match' if a['sha256']==b['sha256'] else 'different')
        rows.append(dict(id=case['id'],left=a,right=b,status=status))
    return dict(schema='gitev.cross-language.v1',contract_sha256=digest_json_strict(contract),suite_sha256=digest_json_strict(cases),cases=rows,observed_match=all(r['status']=='match' for r in rows),behavioral_verified=False,execution_authorized=False,publication_authorized=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('contract','cases','left','right'): p.add_argument('--'+key,required=True)
    p.add_argument('--trusted-local',action='store_true'); p.add_argument('--timeout',type=float,default=5)
    a=p.parse_args(argv)
    if not a.trusted_local: p.error('--trusted-local required')
    with open(a.contract) as f: contract=json.load(f)
    with open(a.cases) as f: cases=json.load(f)
    print(json.dumps(compare(contract,cases,json.loads(a.left),json.loads(a.right),trusted_local=True,timeout=a.timeout),indent=2))

if __name__=='__main__': main()
