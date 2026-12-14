from contextlib import contextmanager
import pytest
from gitev.urt_receipt import publish

@pytest.mark.parametrize('status',['sandbox_candidate','rolled_back'])
def test_publish(status):
    calls=[]
    class Client:
        def __init__(self,state,source): calls.append((state,source))
        def __enter__(self): return self
        def __exit__(self,*args): pass
        @contextmanager
        def span(self,uri,**kwargs):
            calls.append((uri,kwargs)); yield self
        def commit_output(self,urn,payload): calls.append((urn,payload))
    report=dict(status=status,plan_sha256='a'*64,completed=['s1'],publication_authorized=False,execution_authorized=False,error='secret')
    result=publish(report,'/tmp/state','operator',factory=Client)
    assert result['status']==status and result['output_urn']==calls[-1][0]
    assert 'secret' not in str(calls) and not result['publication_authorized']

def test_reject():
    with pytest.raises(ValueError): publish({'status':'blocked'},'.','operator')
