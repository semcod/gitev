"""Conservative advisory VRAM budgets from explicit model metadata."""
import argparse
import json
from pathlib import Path

MIB = 1024**2

def positive(value):
    if type(value) is not int or value <= 0:
        raise ValueError('expected positive integer')
    return value


def estimate(profile, context_tokens, parallel=1):
    context_tokens, parallel = positive(context_tokens), positive(parallel)
    weights, layers, heads, key, value, scalar = [positive(profile[k]) for k in ('weight_bytes','layers','kv_heads','key_dim','value_dim','kv_bytes_per_element')]
    if context_tokens > positive(profile['max_context']):
        raise ValueError('context exceeds profile limit')
    runtime = positive(profile.get('runtime_mib', 512))
    kv = layers * heads * (key + value) * scalar * context_tokens * parallel
    base = (weights + kv + MIB - 1)//MIB + runtime
    budget = (base * 120 + 99)//100
    return dict(weight_bytes=weights, kv_bytes=kv, runtime_mib=runtime, required_mib=budget, safety_percent=20, measured=False)


def prepare(jobs, profiles):
    result = []
    for job in jobs:
        j = dict(job)
        if 'required_mib' not in j:
            j['required_mib'] = estimate(profiles[j['model']], j['context_tokens'], j.get('parallel',1))['required_mib']
        result.append(j)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs', required=True)
    p.add_argument('--profiles', required=True)
    a = p.parse_args()
    print(json.dumps(prepare(json.loads(Path(a.jobs).read_text()), json.loads(Path(a.profiles).read_text())), indent=2))

if __name__ == '__main__': main()
