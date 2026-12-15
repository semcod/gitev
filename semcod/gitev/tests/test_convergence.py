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


def test_cyclic_repository_groups():
    graph = {
        'schema': 'grapholog.graph.v1',
        'nodes': [
            {'id': 'p1', 'kind': 'project', 'label': 'semcod/a'},
            {'id': 'p2', 'kind': 'project', 'label': 'semcod/b'},
            {'id': 'p3', 'kind': 'project', 'label': 'semcod/c'},
            {'id': 's1', 'kind': 'symbol', 'project_id': 'p1', 'path': 'a.py', 'symbol': {'qualname': 'fa'}},
            {'id': 's2', 'kind': 'symbol', 'project_id': 'p2', 'path': 'b.py', 'symbol': {'qualname': 'fb'}},
            {'id': 's3', 'kind': 'symbol', 'project_id': 'p3', 'path': 'c.py', 'symbol': {'qualname': 'fc'}},
        ],
        'edges': [
            {'source': 's1', 'target': 's2', 'kind': 'calls'},
            {'source': 's2', 'target': 's1', 'kind': 'imports'},
            {'source': 's2', 'target': 's3', 'kind': 'calls'},
        ],
    }
    res = compare(graph, graph, graph)
    assert res['metrics']['baseline']['cyclic_repository_groups'] == [['semcod/a', 'semcod/b']]
    assert res['metrics']['baseline']['cross_edges'] == 3
