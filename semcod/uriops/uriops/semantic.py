"""Conservative name-independent structural fingerprints, not semantic proof."""
import ast
from collections import defaultdict
from .discovery import digest


def fingerprint(node):
    body = ast.Module(body=node.body, type_ignores=[])
    return digest(ast.dump(body, include_attributes=False))


def candidates(old, new):
    # Match only unique bodies with identical signatures, absent old location
    # and genuinely new target location. Never infer authority.
    def location(r):
        return (r['project'], r['path'], r['symbol'])
    a, b = defaultdict(list), defaultdict(list)
    for rows, index in ((old,a),(new,b)):
        for r in rows:
            if r.get('body_fingerprint'):
                index[(r['body_fingerprint'],r['contract'])].append(r)
    oldloc = {location(r) for r in old}; newloc = {location(r) for r in new}
    result=[]
    for key in sorted(a.keys() & b.keys()):
        if len(a[key]) != 1 or len(b[key]) != 1: continue
        x,y=a[key][0],b[key][0]
        if location(x) in newloc or location(y) in oldloc: continue
        if x['ast']==y['ast'] and x['project']!=y['project']: continue
        result.append({'source':x,'target':y,'status':'candidate','match':'body_and_signature','execution_allowed':False,'alias_allowed':False})
    return result
