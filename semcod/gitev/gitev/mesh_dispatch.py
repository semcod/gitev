"""Local authenticated dispatch of read-only history jobs; no remote authority."""
import time
from pathlib import Path
from .worker_scheduler import schedule
from .mesh_auth import sign, collect
from .mesh_transactions import worker_once
from .mesh_analysis import aggregate


def dispatch(jobs, workers, epoch, endpoints, coordinator, keys, scopes, clock=time.time):
    """Endpoints map worker IDs to (repository root, ledger path).

    Keys are per-worker pairs (request key, response key), supplied out of band.
    Scopes are explicit project allowlists per worker. No automatic retries.
    """
    if not coordinator:
        raise ValueError('missing coordinator')
    placement = schedule(jobs, workers, epoch, int(clock()))
    by_id = {j['job_id']: j for j in jobs}
    receipts, events = [], []
    for assignment in placement['assignments']:
        wid, jid = assignment['worker'], assignment['job_id']
        job = by_id[jid]
        if wid not in endpoints or wid not in keys or job['project'] not in scopes.get(wid, ()):
            events.append(dict(job_id=jid, worker=wid, status='blocked'))
            continue
        root, db = endpoints[wid]
        request_key, response_key = keys[wid]
        try:
            envelope = sign(job, request_key, coordinator, wid, 'job', int(clock()))
            # Worker checks freshness on receipt; response uses fresh completion time.
            reply = worker_once(Path(root), Path(db), envelope, {coordinator: request_key}, wid, response_key)
            result = collect(job, reply, {wid: response_key}, coordinator, wid, int(clock()))
            receipts.append(result)
            events.append(dict(job_id=jid, worker=wid, status='completed'))
        except Exception as exc:
            events.append(dict(job_id=jid, worker=wid, status='failed', error_type=type(exc).__name__))
    report = aggregate(jobs, receipts)
    report.update(placement=placement, events=events, authenticated=True, transport='local', publication_authorized=False)
    return report
