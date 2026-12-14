import json
from pathlib import Path
import pytest
from gitev.partition_benchmark import benchmark

EX=Path(__file__).resolve().parents[1]/'examples'

def inputs():
    return [json.loads((EX/f'partition-{name}.json').read_text()) for name in ('graph','history')]

def test_comparison():
    g,h=inputs()
    r=benchmark(g,h,[.9,.3,.5,.5])
    assert len(r['variants'])==3
    assert r['variants'][0]['covered_symbols']==2
    assert r['variants'][0]['retention']==.5
    assert r['pareto_thresholds']==[.3,.5,.9]
    assert not r['execution_authorized']

def test_empty_and_invalid():
    g,h=inputs()
    assert benchmark(g,{'hotspots':[]})['pareto_thresholds']==[]
    with pytest.raises(ValueError): benchmark(g,h,[0])
