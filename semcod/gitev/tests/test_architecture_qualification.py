import json
from pathlib import Path
import pytest
from gitev.architecture_decision import project
from gitev.architecture_qualification import prepare
from uriops.refresh import refresh
from uriops.discovery import digest
from gitev.four_state import inventory


def test_bridge(tmp_path):
    root=tmp_path/'repos'; src=root/'semcod/a'; dst=root/'semcod/parser'
    for p in (src,dst): p.mkdir(parents=True); (p/'pyproject.toml').write_text('[project]\nname="'+p.name+'"\nversion="1.0"\n')
    (src/'core.py').write_text('def a(x):\n    return x+1\n')
    refresh(root,tmp_path/'registry'); reg=json.loads((tmp_path/'registry/current.json').read_text())
    report={'pareto':['connected'],'variants':[{'algorithm':'connected','candidates':[{'entities':['semcod/a/core.py::a'],'internal_edges':0,'incoming_edges':0,'outgoing_edges':0}]}]}
    scopes=['scope://github.com/semcod/'+x for x in ('a','parser')]
    packet=project(report,reg['revision'],scopes)
    decision=dict(projection=packet,status='advisory',choice='0',selected=packet['candidates'][0])
    spec=dict(target='semcod/parser/core.py',baselines={k:'urn:sha256:'+digest(inventory(root/k)) for k in ('semcod/a','semcod/parser')})
    compiler=Path(__file__).resolve().parents[3]/'wellmanifest/refactoring/compiler.py'
    result=prepare(report,decision,reg,root,spec,compiler)
    assert result['status']=='compiled_review_only' and not result['execution_authorized']
    assert any(s['operation']=='refactor.extract_function' for s in result['plan']['steps'])
    packet=project(report,reg['revision'],scopes[:1]); decision.update(projection=packet,selected=packet['candidates'][0])
    with pytest.raises(ValueError,match='outside decision scope'): prepare(report,decision,reg,root,spec,compiler)
