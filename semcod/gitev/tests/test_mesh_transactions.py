import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from gitev.mesh_transactions import run_once, TransactionPending
from gitev.mesh_analysis import digest


def job():
    body = dict(project='org/repo', commit='a'*40, operation='proc://gitev/history/analyze/v1')
    return dict(body, job_id=digest(body))


def result(j):
    body = dict(job_id=j['job_id'], project=j['project'], commit=j['commit'], rows=[])
    return dict(body, sha256=digest(body))


def test_reopen(tmp_path):
    db = tmp_path/'tx.db'
    j = job()
    assert run_once(db, 'actor', j, result) == result(j)
    assert run_once(db, 'actor', j, lambda _: pytest.fail('replayed')) == result(j)


def test_concurrent(tmp_path):
    db = tmp_path/'tx.db'
    started, release = Event(), Event()
    def handler(j):
        started.set()
        assert release.wait(5)
        return result(j)
    with ThreadPoolExecutor(1) as pool:
        f = pool.submit(run_once, db, 'actor', job(), handler)
        try:
            assert started.wait(5)
            with pytest.raises(TransactionPending):
                run_once(db, 'actor', job(), result)
        finally:
            release.set()
        assert f.result() == result(job())


def test_failed(tmp_path):
    def fail(j):
        raise RuntimeError('failure')
    db = tmp_path/'tx.db'
    with pytest.raises(RuntimeError):
        run_once(db, 'actor', job(), fail)
    with pytest.raises(TransactionPending):
        run_once(db, 'actor', job(), result)
