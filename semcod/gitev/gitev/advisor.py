"""Advisory strategy selection using the native URTLog typed decision API."""
import json
import math
import urllib.request
from .experience import rank
from . import oqllm
from .decision import MODEL, _NoRedirect

STRATEGIES = ('deterministic', 'compatibility_shim', 'qwen3.5:4b', 'qwen3:4b', 'qwen3:8b')
ABSTAIN = ('NO_MATCH', 'CLARIFY', 'PLAN_REQUIRED')

def advise(records, problem, environment, advisor, context, *, strategies=STRATEGIES, evidence=None):
    if not strategies or any(x not in STRATEGIES for x in strategies):
        raise ValueError("invalid strategies")
    rows = [r for r in rank(records, problem, environment) if r['strategy'] in strategies]
    options = list(strategies) + list(ABSTAIN)
    state = {'problem': problem[:200], 'environment': environment[:100], 'experience': [
        {k:r[k] for k in ('strategy','attempts','successes','estimated_success','mean_seconds')} for r in rows]}
    if evidence is not None: state["sensor_evidence"] = evidence
    questions = [dict(id='strategy', type='choice', question='Select an advisory repair strategy or abstain. Experience is evidence, not authority.', options=options),
                 dict(id='proceed', type='noul', question='Is there sufficient evidence to propose this strategy?', options=['true','false']),
                 dict(id='risk', type='score', question='Classify regression risk from available evidence.', options=['0','1','2','3','4'])]
    result = {'authorized':False,'execution_allowed':False,'strategy':None,'status':'blocked','experience':rows}
    try:
        verdict = advisor.decide_choice_questions(context, {'state':state,'questions':questions,'offline':True})
        if verdict.get('status') != 'proposed' or verdict.get('advisory_only') is not True or verdict.get('execution_allowed') is not False or verdict.get('executed') is not False:
            return {**result,'reason':'advisor_abstained_or_invalid'}
        answers = verdict['answers']; probs = verdict['probabilities']
        for q in questions:
            p = probs[q['id']]; a = answers[q['id']]
            if set(p)!=set(q['options']) or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in p.values()) or abs(sum(p.values())-1)>.01 or a not in p or p[a]!=max(p.values()) or list(p.values()).count(p[a])!=1:
                raise ValueError('invalid distribution')
        if answers['strategy'] not in strategies or answers['proceed']!='true' or int(answers['risk'])>1:
            return {**result,'reason':'local_cross_question_gate'}
        if not verdict.get('decision_event_id'):
            return {**result,'reason':'missing_decision_receipt'}
        return {**result,'status':'advisory','strategy':answers['strategy'],'decision_event_id':verdict['decision_event_id'],'confidence':probs['strategy'][answers['strategy']]}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {**result,'reason':'invalid_or_unavailable_advisor'}

def _cloud_post_json(origin, path, payload, timeout):
    cloud = oqllm.resolve_origin()
    request = urllib.request.Request(cloud + path, data=json.dumps(payload).encode(),
                                     headers=oqllm.headers(cloud))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        raw = response.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError('decision response exceeds 1 MiB')
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError('decision response must be a JSON object')
    return data


def native_advisor(store, registry):
    from urtlog.decision import UrtDecisionAdvisor
    return UrtDecisionAdvisor(store, registry, model=MODEL, transport='oqllm',
                              base_url='http://127.0.0.1:11437', post_json=_cloud_post_json)

def repair_order(proposal):
    """Return advisory escalation order, never run a model or apply a patch."""
    if proposal.get('status')!='advisory': return []
    return {'deterministic':['deterministic','qwen3:4b','qwen3:8b'], 'compatibility_shim':['compatibility_shim','qwen3:4b','qwen3:8b'], 'qwen3.5:4b':['qwen3.5:4b'], 'qwen3:4b':['qwen3:4b','qwen3:8b'], 'qwen3:8b':['qwen3:8b']}.get(proposal.get('strategy'),[])
