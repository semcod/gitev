import json
import os
import pytest
from gitev.session_control import identity, inspect, request_stop, check_stop

def test_stop(tmp_path):
    ledger=tmp_path/'session-status'; ledger.mkdir(); sid='a'*32
    record={'status':'running','owner':identity(os.getpid())}
    assert inspect(record)['observed_status']=='running'
    (ledger/(sid+'.json')).write_text(json.dumps(record))
    assert request_stop(tmp_path,sid)['status']=='stop_requested'
    assert request_stop(tmp_path,sid)['status']=='stop_requested'
    with pytest.raises(RuntimeError): check_stop(ledger/(sid+'.stop'))

def test_stale(tmp_path):
    owner=identity(os.getpid()); owner['start_ticks']='invalid'
    assert inspect({'status':'running','owner':owner})['observed_status']=='reconciliation_required'
    assert inspect({'status':'running'})['observed_status']=='unknown'
    with pytest.raises(ValueError): request_stop(tmp_path,'../bad')
