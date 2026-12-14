"""Bounded differential property probes for trusted local functions."""
import argparse
import importlib
import inspect
import json
from .behavioral_similarity import compare


def check(left, right, *, seed=0, examples=100):
    from hypothesis import find, settings, strategies as st, Phase
    from hypothesis.errors import NoSuchExample
    import random
    if not 1 <= examples <= 10000:
        raise ValueError('examples must be in 1..10000')
    sig = inspect.signature(left)
    if sig != inspect.signature(right):
        raise ValueError('matching signatures required')
    strategies = []
    for p in sig.parameters.values():
        if p.kind not in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD):
            raise ValueError('unsupported parameter kind')
        mapping = {int: st.integers, bool: st.booleans, str: lambda: st.text(max_size=128)}
        if p.annotation not in mapping:
            raise ValueError('explicit int, bool or str annotation required')
        strategies.append(mapping[p.annotation]())
    count = 0
    def differs(values):
        nonlocal count
        count += 1
        report = compare(left, right, [{'id':'property','args':list(values)}])
        if report['cases'][0]['status'] == 'unsupported':
            raise ValueError('unsupported observation')
        return not report['observed_match']
    try:
        values = find(st.tuples(*strategies), differs, settings=settings(max_examples=examples, database=None, deadline=None, phases=(Phase.generate, Phase.shrink)), random=random.Random(seed))
    except NoSuchExample:
        cases = []
    else:
        cases = [{'id':'counterexample','args':list(values)}]
    return {'schema':'gitev.property_behavior.v1','seed':seed,'max_examples':examples,'probes':count,'counterexamples':cases,'status':'difference_found' if cases else 'no_difference_found','behavioral_verified':False,'execution_authorized':False,'publication_authorized':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('left','right'): p.add_argument('--'+name,required=True)
    p.add_argument('--seed',type=int,default=0); p.add_argument('--examples',type=int,default=100)
    p.add_argument('--trusted-local',action='store_true'); a=p.parse_args(argv)
    if not a.trusted_local: p.error('explicit --trusted-local required')
    def load(ref):
        module,name=ref.split(':',1); return getattr(importlib.import_module(module),name)
    print(json.dumps(check(load(a.left),load(a.right),seed=a.seed,examples=a.examples),indent=2))

if __name__=='__main__': main()
