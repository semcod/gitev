import json
from pathlib import Path
import pytest
from gitev.architecture_decision import project

REPORT=Path(__file__).resolve().parents[1]/'examples/multi-partition.json'

def test_deduplicate():
    p=project(json.loads(REPORT.read_text()),'a'*64,['scope://github.com/semcod/a'])
    assert len(p['candidates'])==1
    assert p['candidates'][0]['algorithms']==['connected','greedy','louvain']
    assert p['options']==['0','MORE_EVIDENCE','STOP']

def test_scope():
    assert not project(json.loads(REPORT.read_text()),'a'*64,[])['candidates']

def test_conflict():
    r=json.loads(REPORT.read_text()); r['variants'][2]['candidates'][0]['internal_edges']=99
    with pytest.raises(ValueError): project(r,'a'*64,['scope://github.com/semcod/a'])
