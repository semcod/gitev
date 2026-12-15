"""Domain facts for the upstream Policy DSL; never an execution authority."""
import argparse
import hashlib
import json
from pathlib import Path


def facts(diff, *, known_repair=False, budget_available=False):
    if type(known_repair) is not bool or type(budget_available) is not bool:
        raise ValueError('explicit boolean inputs required')
    changes = diff['changes']
    names = [c['sensor'] for c in changes]
    sensor_set = set(names)
    complete = bool(changes) and len(names) == len(sensor_set) and ({'syntax','unit'} <= sensor_set or sensor_set == {'integration'})
    valid = {'stable','regression','preexisting_failure','recovered'}
    complete = complete and all(c['classification'] in valid for c in changes)
    return {'EVIDENCE_COMPLETE': complete,
            'REGRESSION': any(c['classification']=='regression' for c in changes),
            'KNOWN_REPAIR': known_repair, 'BUDGET_AVAILABLE': budget_available}


def packet(diff, **kwargs):
    # No raw diagnostics, paths or prompts in the policy context.
    return {'schema':'gitev.sensor-policy-input/v1', 'facts':facts(diff, **kwargs),
            'evidence_sha256':hashlib.sha256(json.dumps(diff,sort_keys=True,allow_nan=False).encode()).hexdigest(),
            'policy_status':'not_evaluated', 'authorized':False}


def main():
    p=argparse.ArgumentParser(); p.add_argument('diff'); p.add_argument('--known-repair',action='store_true'); p.add_argument('--budget-available',action='store_true'); a=p.parse_args()
    print(json.dumps(packet(json.loads(Path(a.diff).read_text()),known_repair=a.known_repair,budget_available=a.budget_available),indent=2))
