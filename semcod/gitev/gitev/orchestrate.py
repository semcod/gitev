"""Bounded, opt-in candidate repair orchestration; never publishes changes."""
import argparse
import json
import time
from .instrumentation import emit_attempt, sensor_maps
from pathlib import Path
from . import four_state, repair_loop, typed_patch, ollama_runtime
from .live import Events
from .stream import MODELS


def run(out, side, file, image, registry, root, *, old=None, new=None,
        budget=3, port=11434, model=None, apply=False, record_diff=False, word_only=False,
        learning_problem=None, learning_environment=None,
        probe=four_state.compare, deterministic=repair_loop.run,
        decide=ollama_runtime.select, patch=typed_patch.run):
    if side not in ('source', 'target') or type(budget) is not int or not 1 <= budget <= 10:
        raise ValueError('invalid side or budget')
    if model is not None and model not in MODELS:
        raise ValueError('unsupported generator model')
    generators = (model,) if model is not None else ('qwen3:4b', 'qwen3:8b')
    if word_only and (old or new):
        raise ValueError('word-only mode excludes module rewrites')
    if bool(old) != bool(new): raise ValueError('both module names required')
    out = Path(out).resolve(strict=True)
    events = Events(out/'events.jsonl', 'refactor-001')
    attempts = []
    if bool(learning_problem) != bool(learning_environment):
        raise ValueError('both learning labels required')
    def learn(strategy, result, report, started, decision):
        if not learning_problem: return
        try:
            before, after = sensor_maps(report)
            # Reverted attempts are not successful even if a later probe passes.
            if result['status'] == 'repair_reverted' and all(v=='pass' for v in after.values()):
                raise ValueError('ambiguous reverted outcome')
            if result['status'] not in ('probes_passed','repair_reverted'): return
            emit_attempt(out/'learning-events.jsonl', problem=learning_problem,
                         environment=learning_environment, strategy=strategy,
                         before=before, after=after, duration=time.monotonic()-started,
                         outcome=result['status'], decision=decision)
        except (ValueError, KeyError, OSError) as exc:
            events.emit('logs','Learning evidence unavailable: '+type(exc).__name__,kind='LEARNING_BLOCKED')

    def finish(status):
        events.emit('policy', status+'; publication blocked', kind='ORCHESTRATION_FINISHED')
        return {'status':status, 'attempts':attempts, 'publication_authorized':False}
    def inspect():
        report = probe(out,image)
        changes = [c for s in ('source','target') for c in report[s]['diff']['changes']]
        if not changes or any(not report[s]['diff']['changes'] for s in ('source','target')) or any(c['before']!='pass' or c['after'] not in ('pass','fail') for c in changes):
            return report, 'blocked_evidence'
        return report, 'regression' if any(c['after']=='fail' for c in changes) else 'probes_passed'
    report,status=inspect()
    if status!='regression': return finish(status)
    if not apply: return finish('explicit_apply_required')
    if old and new:
        started=time.monotonic()
        result=deterministic(out,side,file,old,new,image)
        attempts.append({'strategy':'deterministic','status':result['status']})
        report,status=inspect()
        learn('deterministic',result,report,started,'deterministic')
        if status!='regression': return finish(status)
        if result['status'] not in ('repair_reverted','no_matching_import'): return finish('blocked_repair_result')
    used=set()
    while budget>=2:
        options = [m for m in generators if m not in used]
        if not options: break
        failing=[s for s in ('source','target') if any(c['after']=='fail' for c in report[s]['diff']['changes'])]
        if side not in failing: return finish('blocked_other_project_regression')
        budget-=1
        started=time.monotonic()
        choice=decide(report[side],registry,root,events,options,port=port,budget=1)
        if choice.get('status')!='advisory' or choice.get('strategy') not in options:
            return finish('decision_blocked')
        selected = choice['strategy']
        used.add(selected)
        budget -= 1
        # Operator opt-in authorizes only this bounded candidate patch, not publication.
        scope = {'word_only': True} if word_only else {}
        result=patch(out,side,file,image,model=selected,port=port,apply=True,record_diff=record_diff,**scope)
        attempt = {'strategy': selected, 'status': result['status']}
        attempts.append(attempt)
        if result['status'] == 'proposal_rejected':
            attempt['reason'] = result['reason']
            return finish('proposal_rejected')
        if result['status'] not in ('probes_passed', 'repair_reverted'):
            return finish('blocked_patch_result')
        report,status=inspect()
        learn(selected,result,report,started,selected)
        if status!='regression': return finish(status)
        if result['status']!='repair_reverted': return finish('blocked_patch_result')
    return finish('budget_or_strategies_exhausted')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('out','side','file','image','registry','root'): p.add_argument('--'+k,required=True)
    for k in ('old','new'): p.add_argument('--'+k)
    p.add_argument('--budget',type=int,default=3); p.add_argument('--port',type=int,default=11434)
    p.add_argument('--model', choices=MODELS,
                   help='Offer D1 only this generator. By default D1 can choose qwen3:4b or qwen3:8b.')
    p.add_argument('--learning-problem'); p.add_argument('--learning-environment')
    p.add_argument('--word-only',action='store_true',help=typed_patch.WORD_HELP)
    p.add_argument('--apply',action='store_true'); p.add_argument('--record-diff',action='store_true')
    result=run(**vars(p.parse_args(argv))); print(json.dumps(result,indent=2))
    return 0 if result['status']=='probes_passed' else 2

if __name__=='__main__': raise SystemExit(main())
