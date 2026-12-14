"""Conservative local gate; not a Policy DSL interpreter."""
import hashlib
import json

REQUIRED = ('dependency_boundary_validated', 'independent_lifecycle_validated', 'cost_benefit_validated', 'contract_validated')

def evaluate(record):
    facts = record['facts']
    proposal = record.get('proposal', {})
    decision = proposal.get('decision', 'collect_evidence')
    missing = []
    if decision in ('module', 'package', 'repository'):
        if facts.get('changes', 0) < 20: missing.append('minimum_change_count')
        if facts.get('active_months', 0) < 3: missing.append('minimum_active_months')
        if not any(e.get('jaccard', 0) >= .75 for e in facts.get('coupling', [])): missing.append('strong_evolutionary_coupling')
        # These checks require independently collected evidence, not LLM assertions.
        missing.extend(REQUIRED)
    from .falsification import assess
    falsification = assess(facts) if decision in ('module', 'package', 'repository') else None
    if falsification:
        missing.extend(falsification['unknown'])
    status = 'insufficient_evidence' if missing or record.get('status') != 'advisory' else 'advisory_only'
    if falsification and falsification['status'] == 'rejected':
        status = 'rejected'
    return {'falsification': falsification, 'policy_id':'gitev.local-gate/v2', 'policy_status':status, 'missing_evidence':missing,
            'effective_decision':'collect_evidence' if status != 'advisory_only' else decision,
            'authorized':False, 'evidence_digest':hashlib.sha256(json.dumps(facts,sort_keys=True).encode()).hexdigest()}
