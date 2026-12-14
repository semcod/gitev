"""Publish a local execution report as a native URTLog observation, not authority."""
import argparse
import hashlib
import json
from pathlib import Path

URI = 'proc://gitev/recipe/observe/v1'

def publish(report, state, principal, *, factory=None):
    if not principal or not principal.strip():
        raise ValueError('principal required')
    if report.get('status') not in {'sandbox_candidate', 'rolled_back'}:
        raise ValueError('terminal execution report required')
    if report.get('publication_authorized') is not False or report.get('execution_authorized') is not False:
        raise ValueError('unexpected authority')
    plan = report.get('plan_sha256', '')
    if not isinstance(plan, str) or len(plan) != 64 or any(c not in '0123456789abcdef' for c in plan):
        raise ValueError('invalid plan fingerprint')
    completed = report.get('completed')
    if not isinstance(completed, list) or any(not isinstance(s,str) for s in completed):
        raise ValueError('invalid completed steps')
    # Do not export arbitrary exception text, paths, prompts or code.
    raw = json.dumps(report, sort_keys=True, allow_nan=False).encode()
    sha = hashlib.sha256(raw).hexdigest()
    urn = 'urn:gitev:execution:' + sha
    payload = {'report_sha256':sha, 'plan_sha256':plan, 'status':report['status'],
               'completed_count':len(completed), 'provenance':'local_report_unverified',
               'execution_authorized':False, 'publication_authorized':False}
    if factory is None:
        from urtlog import UrtClient
        factory = UrtClient
    with factory(str(state), source='gitev') as client:
        with client.span(URI, inputs={'urn:gitev:plan:'+plan: {'sha256':plan}},
                         commissioned_by=principal, executed_by=principal) as span:
            span.commit_output(urn, payload)
    return {'output_urn':urn, 'operation':URI, **payload}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',required=True); p.add_argument('--state',required=True); p.add_argument('--principal',required=True)
    a=p.parse_args()
    print(json.dumps(publish(json.loads(Path(a.report).read_text()),a.state,a.principal),indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
