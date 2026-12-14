import json
from gitev.orchestrate import run
from gitev.urt_learning import correlate

def test_automatic_learning(tmp_path):
    healthy=False
    def probe(*args):
        return {s:{'diff':{'changes':[dict(sensor='unit',before='pass',after='pass' if healthy or s=='target' else 'fail')]}} for s in ('source','target')}
    def repair(*args):
        nonlocal healthy
        healthy=True
        return {'status':'probes_passed'}
    result=run(tmp_path,'source','a.py','image','registry','root',old='a',new='b',apply=True,probe=probe,deterministic=repair,learning_problem='import',learning_environment='py311')
    assert result['status']=='probes_passed'
    rows=[json.loads(l) for l in (tmp_path/'learning-events.jsonl').read_text().splitlines()]
    assert len(rows)==4
    assert correlate(rows,'import','py311')['ranking'][0]['successes']==1
    assert not correlate(rows[:-2]+rows[-1:],'import','py311')['ranking']
