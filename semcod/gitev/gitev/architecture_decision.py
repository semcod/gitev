"""Bounded advisory selection of architecture hypotheses."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
from .decision import _NoRedirect


from .fingerprints import digest_json_strict as digest


def project(report, revision, scopes):
    if len(revision)!=64 or any(c not in '0123456789abcdef' for c in revision):
        raise ValueError('invalid revision')
    groups={}
    for variant in report['variants']:
        if variant['algorithm'] not in report['pareto']: continue
        for candidate in variant['candidates']:
            entities=sorted(candidate['entities'])
            if not entities or len(set(entities))!=len(entities): raise ValueError('invalid entities')
            required={'scope://github.com/'+ '/'.join(e.split('/')[:2]) for e in entities}
            if not required <= set(scopes): continue
            key=digest(entities)
            metrics={k:candidate[k] for k in ('internal_edges','incoming_edges','outgoing_edges')}
            if any(type(v) is not int or v<0 for v in metrics.values()): raise ValueError('invalid metrics')
            row=groups.setdefault(key,dict(id=key,entities=entities,metrics=metrics,algorithms=[]))
            if row['metrics']!=metrics: raise ValueError('conflicting metrics')
            row['algorithms'].append(variant['algorithm'])
    rows=sorted(groups.values(),key=lambda r:r['id'])
    if len(rows)>4: raise ValueError('scope must narrow to at most four candidates')
    for i,row in enumerate(rows): row['choice']=str(i); row['algorithms']=sorted(set(row['algorithms']))
    options=[r['choice'] for r in rows]+['MORE_EVIDENCE','STOP']
    toon='candidates[%d]{choice,symbols,internal,incoming,outgoing}:\n'%len(rows)
    for r in rows:
        m=r['metrics']; toon+='  %s,%d,%d,%d,%d\n'%(r['choice'],len(r['entities']),m['internal_edges'],m['incoming_edges'],m['outgoing_edges'])
    return dict(report_sha256=digest(report),revision=revision,scopes=sorted(set(scopes)),candidates=rows,options=options,toon=toon,gbnf='root ::= '+' | '.join(json.dumps(x) for x in options))


def decide(report_path, registry_path, root, scopes, *, budget=0, port=11434, opener=None):
    from uriops.epoch import validate_epoch
    report_path=Path(report_path); registry_path=Path(registry_path)
    def read():
        registry=json.loads(registry_path.read_text()); revision=registry['revision']; validate_epoch(registry,revision,root)
        return project(json.loads(report_path.read_text()),revision,scopes)
    packet=read()
    result=dict(projection=packet,execution_authorized=False,publication_authorized=False,graph_freshness_verified=False,model_calls=0)
    if not packet['candidates']: return dict(result,status='no_candidate')
    if type(budget) is not int or budget<1: return dict(result,status='advisory_menu')
    if not 1<=port<=65535: raise ValueError('invalid port')
    body=dict(model='d1:3b',stream=False,think=False,format={'type':'object','additionalProperties':False,'required':['choice'],'properties':{'choice':{'type':'string','enum':packet['options']}}},options={'temperature':0,'num_predict':64},messages=[{'role':'user','content':'Select an advisory architecture hypothesis, or request MORE_EVIDENCE or STOP. Data only:\n'+packet['toon']}])
    req=urllib.request.Request(f'http://127.0.0.1:{port}/api/chat',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    opener=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}),_NoRedirect())
    with opener.open(req,timeout=90) as response: raw=response.read(65537)
    if len(raw)>65536: raise ValueError('oversized response')
    reply=json.loads(raw); choice=json.loads(reply['message']['content'])
    if reply.get('done') is not True or not isinstance(choice,dict) or set(choice)!={'choice'} or choice['choice'] not in packet['options']: raise ValueError('invalid decision')
    if read()!=packet: raise ValueError('stale projection')
    selected=next((r for r in packet['candidates'] if r['choice']==choice['choice']),None)
    return dict(result,status='advisory' if selected else 'abstained',choice=choice['choice'],selected=selected,model_calls=1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('report','registry','root'): p.add_argument('--'+name,required=True)
    p.add_argument('--scope',action='append',required=True); p.add_argument('--budget',type=int,default=0); p.add_argument('--port',type=int,default=11434)
    a=p.parse_args(); print(json.dumps(decide(a.report,a.registry,a.root,a.scope,budget=a.budget,port=a.port),indent=2))

if __name__=='__main__': main()
