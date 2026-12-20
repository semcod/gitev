"""Benchmark the exact GitEv pair-counting step on captured commit events."""

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from refactor_kernels import count_cochanges


def original(events):
    pairs = Counter()
    for keys in events:
        if len(keys) <= 100:
            for left, right in combinations(sorted(keys), 2):
                if ("::" in left) == ("::" in right):
                    pairs[left, right] += 1
    return dict(pairs)


def measure(function, events, expected):
    start = perf_counter()
    answer = function(events)
    elapsed = (perf_counter() - start) * 1000
    if list(answer.items()) != list(expected.items()):
        raise RuntimeError("reference parity failed")
    return elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    raw = json.loads(args.events.read_text(encoding="utf-8"))
    events = [[event["repo"] + "/" + label for label in event["entities"]] for event in raw]
    expected = original(events)
    methods = [("gitev_python", original),
               ("sorust_reference", lambda rows: count_cochanges(rows, backend="reference")),
               ("sorust_rust", count_cochanges)]
    samples = {name: [] for name, _ in methods}
    # Warm up each path and rotate the measurement order to limit load bias.
    for _, function in methods:
        measure(function, events, expected)
    for index in range(args.repeats):
        offset = index % len(methods)
        for name, function in methods[offset:] + methods[:offset]:
            samples[name].append(measure(function, events, expected))
    timings = {name: median(values) for name, values in samples.items()}
    print(json.dumps({"events": len(events), "eligible_events": sum(len(e) <= 100 for e in events),
                      "distinct_pairs": len(expected), "median_ms": timings,
                      "rust_speedup": median(a / b for a, b in zip(samples["gitev_python"],
                                                                  samples["sorust_rust"])),
                      "ordered_parity": True}, indent=2))


if __name__ == "__main__":
    main()
