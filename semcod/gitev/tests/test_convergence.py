import copy
import json
from pathlib import Path
import pytest
from gitev.convergence import compare


def fixture():
    return json.loads((Path(__file__).parents[1]/'examples/partition-graph.json').read_text())


def test_convergence():
    base=fixture(); target=copy.deepcopy(base)
    target['nodes'].append(dict(id='q',kind='project',label='semcod/parser'))
    target['nodes'][1]['project_id']='q'
    aliases={k:{'semcod/parser/core.py::a':'semcod/a/core.py::a'} for k in ('candidate','expected')}
    result=compare(base,target,target,aliases)
    assert result['direction']=='improved'
    assert result['improvement']['placement_mismatches']==1
    assert result['metrics']['candidate']['cross_edges']==1
    assert not result['execution_authorized']
    assert compare(target,base,target,{'baseline':aliases['candidate'],'expected':aliases['expected']})['direction']=='regressed'


def test_invalid_graph():
    base=fixture(); base['edges'][0]['target']='missing'
    with pytest.raises(ValueError): compare(base,base,base)


def test_missing_symbol():
    base=fixture(); candidate=copy.deepcopy(base)
    candidate['nodes'].pop(); candidate['edges'].pop()
    r=compare(base,candidate,base)
    assert r['missing_symbols']==['semcod/a/core.py::c']
    assert r['direction']=='regressed'
