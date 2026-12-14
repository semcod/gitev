"""Advisory lineage identities; never grant authority or resolve executable aliases."""
from .discovery import digest


def project(symbols, previous=None, moves=()):
    previous = previous or {}
    prior = {r['symbol_id']: r for r in previous.get('capabilities', [])}
    candidates = {m['target']['id']: m['source']['id'] for m in moves}
    rows = []
    for s in symbols:
        sid = s['id']
        old = prior.get(sid)
        # A changed implementation is a new unqualified identity, not inherited trust.
        same = old and old['ast'] == s['ast'] and old['contract'] == s['contract']
        urn = old['urn'] if same else 'urn:uriops:capability:' + digest([sid,s['ast'],s['contract']])
        source = prior.get(candidates.get(sid))
        predecessor = source['urn'] if source else (old['urn'] if old and not same else None)
        if same:
            predecessor = old.get('candidate_predecessor')
        rows.append({'urn':urn,'symbol_id':sid,'project':s['project'],'ast':s['ast'],
                     'contract':s['contract'],'candidate_predecessor':predecessor,
                     'status':'discovered','execution_allowed':False,'alias_allowed':False})
    return sorted(rows,key=lambda r:r['symbol_id'])
