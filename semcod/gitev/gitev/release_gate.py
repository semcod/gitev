"""Fail-closed release review. Local reports are not authenticated evidence."""
import argparse
import json
from pathlib import Path

REQUIRED = ('gitev', 'recipe_e2e_fixture', 'uriops', 'refactoring',
            'native_container', 'native_d1', 'native_qwen3', 'native_urtlog',
            'native_uribus', 'policy_enforcement', 'supply_chain', 'epoch_binding')


def review(report):
    checks = report.get('checks', {})
    if not isinstance(checks, dict):
        raise ValueError('invalid checks')
    missing = [key for key in REQUIRED if not isinstance(checks.get(key), dict)
               or checks[key].get('status') != 'PASS']
    return {'schema': 'gitev.release-review.v1', 'missing_checks': missing,
            'blockers': ['authenticated_evidence_verifier_unavailable'],
            'status': 'blocked', 'production_ready': False,
            'publication_authorized': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report', required=True)
    a = p.parse_args()
    print(json.dumps(review(json.loads(Path(a.report).read_text())), indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
