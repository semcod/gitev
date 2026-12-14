"""Fail-closed policy review of experimental qualification reports."""
import argparse
import hashlib
import json
import runpy
from pathlib import Path


def review(report, bridge, checker, checker_sha256, policy, policy_sha256):
    if hashlib.sha256(Path(policy).read_bytes()).hexdigest() != policy_sha256:
        raise ValueError('policy digest mismatch')
    winner = report.get('winner')
    rows = report.get('results', {})
    baseline = rows.get('baseline', {})
    candidate = rows.get(winner, {}) if isinstance(winner, str) else {}
    tests = baseline.get('tests', [])
    facts = {
        'STATIC_READY': bool(winner and candidate.get('status') == 'pass'),
        'BASELINE_READY': bool(baseline.get('status') == 'pass' and tests and tests == candidate.get('tests')),
        # v0.43 does not provide authenticated behavioral, contract or epoch evidence.
        'DYNAMIC_VERIFIED': False,
        'CONTRACT_VERIFIED': False,
        'EPOCH_CURRENT': False,
    }
    result = runpy.run_path(str(bridge))['run'](checker, policy, facts, checker_sha256)
    return {'winner': winner, 'facts': facts, 'policy_result': result,
            'report_sha256': hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest(),
            'status': 'BLOCKED', 'execution_authorized': False, 'publication_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('report','bridge','checker','checker-sha256','policy','policy-sha256'):
        p.add_argument('--'+key, required=True)
    a = p.parse_args()
    print(json.dumps(review(json.loads(Path(a.report).read_text()), a.bridge, a.checker, a.checker_sha256, a.policy, a.policy_sha256), indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
