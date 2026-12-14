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
