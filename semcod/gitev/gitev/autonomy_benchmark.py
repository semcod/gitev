"""Offline paired benchmark of learned import routing, not LLM inference."""
import argparse
import json
import time
from .recipe_learning import mine
from .repair_loop import rewrite


def run():
    examples = []
    for old, new in [('old.core', 'new.core'), ('legacy.api', 'modern.api')]:
        for i, symbol in enumerate(('train_a', 'train_b', 'holdout_c')):
            examples.append(dict(id=f'{old}-{i}', old_module=old, new_module=new,
                                 before=f'from {old} import {symbol}\n',
                                 after=f'from {new} import {symbol}\n',
                                 split='train' if i < 2 else 'holdout'))
    recipes = mine(examples)
    learned = {r['recipe']['arguments']['old_module']: r['recipe']['arguments']['new_module']
               for r in recipes if r['status'] == 'replay_candidate'}
    tasks = [('a', 'old.core', 'new.core'), ('b', 'legacy.api', 'modern.api'),
             ('c', 'unknown.api', 'replacement.api')]
    rows = []
    for mode in ('cold', 'learned', 'offline_autonomous'):
        for ident, old, target in tasks:
            source = f'from {old} import fresh_{ident}\n'
            expected = f'from {target} import fresh_{ident}\n'
            start = time.perf_counter_ns()
            mapping = {'old.core': 'new.core'}
            if mode != 'cold':
                mapping.update(learned)
            if old in mapping:
                output, count = rewrite(source, old, mapping[old])
                status = 'pass' if count and output == expected else 'fail'
            else:
                status = 'unresolved'
            rows.append(dict(mode=mode, task=ident, status=status,
                             elapsed_ns=time.perf_counter_ns()-start, llm_calls=0, tokens=0))
    summary = {mode: {status: sum(r['mode']==mode and r['status']==status for r in rows)
                      for status in ('pass','fail','unresolved')}
               for mode in ('cold','learned','offline_autonomous')}
    return dict(schema='gitev.autonomy-benchmark.v1', fixture=True,
                validation='exact_text_only', rows=rows, summary=summary,
                autonomous_scope='offline routing only; no model escalation',
                publication_authorized=False)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(run(), indent=2))

if __name__ == '__main__':
    main()
