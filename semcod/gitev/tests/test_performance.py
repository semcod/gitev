from gitev.performance import Metrics

def test_metrics():
    m=Metrics(); e=dict(call_id='a',model='qwen3:4b',provenance='local_http')
    m.accept(dict(e,kind='MODEL_CALL_STARTED'))
    m.accept(dict(e,kind='MODEL_CALL_FINISHED',eval_count=12))
    m.accept(dict(e,kind='MODEL_CALL_FINISHED',eval_count=12))
    m.accept(dict(e,call_id='b',provenance='injected',kind='MODEL_CALL_FINISHED',eval_count=99))
    r=m.report(); assert r['models']['qwen3:4b']['eval_count']==12
    assert r['models']['qwen3:4b']['finished']==1
    assert r['models']['d1:3b']['eval_count'] is None
    assert r['llm_avoidance_rate'] is None
    m2=Metrics(); q=dict(call_id='q35',model='qwen3.5:4b',provenance='local_http')
    m2.accept(dict(q,kind='MODEL_CALL_STARTED'))
    m2.accept(dict(q,kind='MODEL_CALL_FINISHED',eval_count=42,prompt_eval_count=300,total_duration=5000))
    r2=m2.report()
    assert r2['models']['qwen3.5:4b']['finished']==1 and r2['models']['qwen3.5:4b']['eval_count']==42


def test_systemone_usage():
    metrics = Metrics()
    event = dict(call_id='d1-test', model='d1:2b', provenance='local_http')
    metrics.accept(dict(event, kind='MODEL_CALL_STARTED'))
    metrics.accept(dict(event, kind='MODEL_CALL_FINISHED', prompt_eval_count=156, eval_count=0))
    counts = metrics.report()['models']['d1:2b']
    assert counts['started'] == counts['finished'] == 1
    assert counts['prompt_eval_count'] == 156 and counts['eval_count'] == 0
