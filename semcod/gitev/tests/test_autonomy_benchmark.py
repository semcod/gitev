from gitev.autonomy_benchmark import run


def test_paired_learning():
    r = run()
    assert r['summary']['cold'] == {'pass':1,'fail':0,'unresolved':2}
    assert r['summary']['learned'] == {'pass':2,'fail':0,'unresolved':1}
    assert r['summary']['offline_autonomous'] == r['summary']['learned']
    assert all(x['llm_calls']==0 for x in r['rows'])
    assert not r['publication_authorized']
