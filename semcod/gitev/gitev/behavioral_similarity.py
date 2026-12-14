"""Differential probes for explicitly trusted Python functions; advisory only."""
import argparse
import copy
import hashlib
import importlib
import inspect
import json
from .logic_bridge import digest


def canonical(value):
    # JSON values only; distinguish bool/int and preserve list order.
    if type(value) not in (type(None), bool, int, float, str, list, dict):
        raise ValueError('unsupported result type')
    if isinstance(value, list):
        return [canonical(x) for x in value]
    if isinstance(value, dict):
        if any(type(k) is not str for k in value):
            raise ValueError('non-string key')
        return {k: canonical(v) for k,v in value.items()}
    return value


def probe(fn, case):
    args, kwargs = copy.deepcopy((case['args'], case.get('kwargs', {})))
    inspect.signature(fn).bind(*args, **kwargs)
    try:
        value = fn(*args, **kwargs)
    except Exception as exc:
        result = {'exception': type(exc).__module__ + '.' + type(exc).__qualname__, 'message': str(exc)}
    else:
        result = {'return': canonical(value)}
    result['arguments_after'] = canonical([args, kwargs])
    return digest(result)


def compare(left, right, cases):
    if not cases:
        raise ValueError('nonempty independent cases required')
    ids = set(); rows = []
    for case in cases:
        cid = case['id']
        if not isinstance(cid, str) or not cid or cid in ids or not isinstance(case['args'], list) or not isinstance(case.get('kwargs', {}), dict):
            raise ValueError('invalid or duplicate case')
        ids.add(cid)
        try:
            a, b = probe(left, case), probe(right, case)
            status = 'match' if a == b else 'different'
        except Exception:
            a = b = None; status = 'unsupported'
        rows.append(dict(id=cid, status=status, left_sha256=a, right_sha256=b))
    same_signature = str(inspect.signature(left)) == str(inspect.signature(right))
    return dict(schema='gitev.behavioral_similarity.v1', cases=rows, suite_sha256=digest(cases), signature_match=same_signature, observed_match=all(r['status']=='match' for r in rows), behavioral_verified=False, execution_authorized=False, publication_authorized=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--left',required=True); p.add_argument('--right',required=True)
    p.add_argument('--cases',required=True); p.add_argument('--trusted-local',action='store_true')
    a=p.parse_args(argv)
    if not a.trusted_local: p.error('explicit --trusted-local required; imports execute code')
    def load(ref):
        module, name=ref.split(':',1)
        return getattr(importlib.import_module(module),name)
    with open(a.cases) as f: cases=json.load(f)
    print(json.dumps(compare(load(a.left),load(a.right),cases),indent=2))

if __name__=='__main__': main()
