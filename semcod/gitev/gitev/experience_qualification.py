"""Advisory qualification of correlated URTLog experience; never grants authority."""
import argparse
import json
from pathlib import Path
from .urt_learning import correlate, digest


def qualify(rows, problem, environment):
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError('expected event array')
    # Reject conflicting payloads for a single attempt even when sensor outcomes agree.
    attempts = {}
    conflicts = set()
    for row in rows:
        meta = row.get('metadata')
        m = meta.get('gitev_learning') if isinstance(meta, dict) else None
        if not isinstance(m, dict) or not isinstance(m.get('payload'), dict):
            continue
        p = m['payload']
        aid = p.get('attempt_id')
        if not isinstance(aid, str) or not aid:
            continue
        fingerprint = digest(p)
        if aid in attempts and attempts[aid] != fingerprint:
            conflicts.add(aid)
        attempts[aid] = fingerprint
    report = correlate(rows, problem, environment)
    blocked = bool(conflicts or report['conflicting_events'] or report['rejected'])
    candidates = []
    for c in report['recipe_candidates']:
        eligible = not blocked and c['status'] == 'replay_candidate'
        candidates.append(dict(c, qualification='static_replay_only' if eligible else 'blocked',
                               next_gate='fresh_worktree_qualification' if eligible else 'reconcile_evidence',
                               execution_authorized=False))
    body = dict(schema='gitev.experience-qualification.v1', problem=problem,
                environment=environment, ranking=[] if blocked else report['ranking'],
                candidates=candidates, conflicting_attempts=sorted(conflicts),
                rejected=report['rejected'], conflicting_events=report['conflicting_events'],
                evidence_authenticated=False, execution_authorized=False,
                publication_authorized=False, registry_qualified=False)
    return dict(body, report_sha256=digest(body))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('export', 'problem', 'environment'):
        p.add_argument('--'+name, required=True)
    a = p.parse_args()
    path = Path(a.export)
    rows = ([json.loads(line) for line in path.read_text().splitlines() if line.strip()]
            if path.suffix == '.jsonl' else json.loads(path.read_text()))
    print(json.dumps(qualify(rows, a.problem, a.environment), indent=2))


if __name__ == '__main__':
    main()
