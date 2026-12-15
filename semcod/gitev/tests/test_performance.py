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
    m2=Metrics(); q=dict(call_id='q25',model='qwen2.5-coder:3b',provenance='local_http')
    m2.accept(dict(q,kind='MODEL_CALL_STARTED'))
    m2.accept(dict(q,kind='MODEL_CALL_FINISHED',eval_count=42,prompt_eval_count=300,total_duration=5000))
    r2=m2.report()
    assert r2['models']['qwen2.5-coder:3b']['finished']==1 and r2['models']['qwen2.5-coder:3b']['eval_count']==42
