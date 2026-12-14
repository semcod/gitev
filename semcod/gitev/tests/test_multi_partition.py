import json
from pathlib import Path
import pytest
pytest.importorskip('networkx')
from gitev.multi_partition import compare


def test_algorithms():
    base=Path(__file__).resolve().parents[1]/'examples'
    g=json.loads((base/'partition-graph.json').read_text()); h=json.loads((base/'partition-history.json').read_text())
    r=compare(g,h)
    assert r==compare(g,h)
    assert len(r['variants'])==4
    assert r['variants'][0]['coverage']>0
    assert r['variants'][1]['candidates']==[]
    assert not r['execution_authorized']
    g['edges'].append(dict(source='b',target='a',kind='calls'))
    assert compare(g,h)['variants'][1]['candidates']


def test_empty():
    r=compare(dict(schema='grapholog.graph.v1',snapshot_id='empty',nodes=[],edges=[]),dict(hotspots=[]))
    assert r['pareto']==[]
