import json
from pathlib import Path
import pytest
from gitev.extraction import generate

REPORT={'snapshot_id':'fixture','candidates':[{'status':'review_hypothesis','entities':['semcod/a/core.py::a','semcod/a/core.py::b']}]}
SPEC=dict(index=0,target='semcod/parser/core.py',revision='a'*64,baselines={p:'urn:sha256:'+'b'*64 for p in ('semcod/a','semcod/parser')})

def test_plan():
    r=generate(REPORT,**SPEC)
    assert r==generate(REPORT,**SPEC)
    assert r['dsl'].count('refactor.extract_function')==2
    assert r['dsl'].count('test.differential')==2
    assert not r['execution_authorized']
    assert len(r['refresh_after_steps'])==2

def test_missing_baseline():
    with pytest.raises(ValueError): generate(REPORT,**(SPEC|{'baselines':{}}))

def test_bad_target():
    with pytest.raises(ValueError): generate(REPORT,**(SPEC|{'target':'semcod/parser/../core.py'}))
