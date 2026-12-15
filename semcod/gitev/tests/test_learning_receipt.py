from gitev.learning_receipt import observe_execution
from contextlib import contextmanager

REPORT = dict(status='sandbox_candidate', plan_sha256='a'*64, completed=['s1'], publication_authorized=False, execution_authorized=False)

def test_record():
    class Client:
        def __init__(self,*a,**kw): pass
        def __enter__(self): return self
        def __exit__(self,*a): pass
        @contextmanager
        def span(self,*a,**kw): yield self
        def commit_output(self,urn,payload): assert 'secret' not in str(payload)
    result=observe_execution(dict(REPORT,error='secret'),'state','operator',factory=Client)
    assert result['status']=='recorded' and not result['learning_authorized']

def test_failure():
    def fail(*a,**kw): raise OSError('secret')
    result=observe_execution(REPORT,'state','operator',factory=fail)
    assert result['status']=='delivery_unknown' and result['retry_requires_reconciliation']
    assert 'secret' not in str(result)


def test_durable_uncertain_delivery(tmp_path):
    calls=[]
    def fail(*a,**kw):
        calls.append(1)
        raise OSError('secret')
    db=tmp_path/'delivery.sqlite'
    for _ in range(2):
        result=observe_execution(REPORT,'state','operator',factory=fail,ledger=db)
        assert result['status']=='delivery_unknown'
    assert calls==[1]
