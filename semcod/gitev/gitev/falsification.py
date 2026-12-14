"""Independent, conservative counterevidence assessment."""


def assess(facts):
    rejected, unknown = [], []
    for key in ('generated_code', 'one_time_migration', 'external_coupling_high'):
        value = facts.get(key)
        if value is True:
            rejected.append(key)
        elif value is not False:
            unknown.append(key)
    monthly = facts.get('monthly', {})
    if len(monthly) >= 3 and sum(monthly.values()) > 0:
        if max(monthly.values()) / sum(monthly.values()) >= .8:
            unknown.append('concentrated_change_burst_review')
    else:
        unknown.append('insufficient_temporal_coverage')
    return {'status': 'rejected' if rejected else 'inconclusive' if unknown else 'not_falsified',
            'counterevidence': rejected, 'unknown': unknown}
