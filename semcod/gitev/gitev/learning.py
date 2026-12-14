"""Local advisory learning from explicit sensor outcomes; no execution authority."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from .experience import rank, URI
from .live import Events


def record(problem, environment, strategy, before, after, duration, attempt_id):
    if not before or set(before) != set(after) or any(v != 'pass' for v in before.values()) or any(v not in ('pass','fail') for v in after.values()):
        raise ValueError('incomplete or unhealthy baseline')
    evidence = {'before':before,'after':after}
    digest = hashlib.sha256(json.dumps(evidence,sort_keys=True).encode()).hexdigest()
    return {'kind':'log','stage':'completed','status':'succeeded','uri':URI,'metadata':{'experience':{'schema':'gitev.experience/v1','problem':problem,'environment':environment,'strategy':strategy,'attempt_id':attempt_id,'evidence_urn':'urn:sha256:'+digest,'verified':True,'passed':all(v=='pass' for v in after.values()),'duration_seconds':duration}},'evidence':evidence,'provenance':'local_sensor_report','execution_authorized':False}


def summarize(records, problem, environment):
    valid=[]
    for r in records:
        try:
            m=r['metadata']['experience']; e=r['evidence']
            expected=record(m['problem'],m['environment'],m['strategy'],e['before'],e['after'],m['duration_seconds'],m['attempt_id'])
            if r==expected: valid.append(r)
        except (KeyError,TypeError,ValueError,AttributeError): continue
    return {'ranking':rank(valid,problem,environment),'provenance':'local_reports_not_authenticated','execution_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--records',required=True); p.add_argument('--problem',required=True); p.add_argument('--environment',required=True)
    a=p.parse_args(); rows=[json.loads(line) for line in Path(a.records).read_text().splitlines() if line.strip()]
    print(json.dumps(summarize(rows,a.problem,a.environment),indent=2))

if __name__=='__main__': main()
