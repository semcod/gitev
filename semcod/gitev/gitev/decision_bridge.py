"""Advisory sensor-to-D1 bridge. No mutation or authorization."""
import hashlib
import json
from pathlib import Path
from . import sensors, sensor_policy
from .advisor import advise, STRATEGIES
from .observe import ObservedAdvisor


def propose(diagnostics, *, registry_path, root, advisor, context, events,
            strategies, budget_available=False, records=()):
    from uriops.epoch import validate_epoch
    path = Path(registry_path)
    def blocked(reason):
        events.emit('policy', reason, kind='DECISION_BLOCKED')
        return {'status':'blocked','reason':reason,'execution_authorized':False}
    if budget_available is not True:
        return blocked('BUDGET_REQUIRED')
    if not strategies or len(set(strategies)) != len(strategies) or any(s not in STRATEGIES for s in strategies):
        return blocked('STRATEGIES_REQUIRED')
    try:
        diff = sensors.compare(diagnostics['before'], diagnostics['after'])
        facts = sensor_policy.facts(diff)
        if not facts['EVIDENCE_COMPLETE'] or not facts['REGRESSION'] or any(c['before'] != 'pass' for c in diff['changes']):
            return blocked('NO_ELIGIBLE_REGRESSION')
        snapshot = json.loads(path.read_text())
        revision = snapshot['revision']
        validate_epoch(snapshot, revision, root)
        evidence = {'registry_revision':revision, 'changes':[{k:c[k] for k in ('sensor','classification','before','after')} for c in diff['changes']], 'evidence_sha256':sensor_policy.packet(diff)['evidence_sha256']}
        problem = 'sensor:' + ','.join(c['sensor'] for c in diff['changes'] if c['classification']=='regression')
        result = advise(records, problem, diagnostics['before']['image'], ObservedAdvisor(advisor,events), context, strategies=tuple(strategies), evidence=evidence)
        validate_epoch(json.loads(path.read_text()), revision, root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError):
        return blocked('INVALID_EVIDENCE_OR_STALE_REGISTRY')
    events.emit('policy', 'Decision '+result['status']+'; policy and authority not evaluated', kind='DECISION_PROPOSAL')
    return {**result,'registry_revision':revision,'evidence_sha256':evidence['evidence_sha256'],'execution_authorized':False,'policy_status':'not_evaluated'}
