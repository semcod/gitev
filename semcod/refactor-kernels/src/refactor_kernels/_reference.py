"""Reference semantics extracted from gitev.analyze's co-change loop."""

from collections import Counter
from itertools import combinations, islice

MAX_EVENT_KEYS = 100


def bounded_keys(event):
    if isinstance(event, (str, bytes)):
        raise TypeError("an event must contain entity labels, not a string")
    keys = list(islice(iter(event), MAX_EVENT_KEYS + 1))
    if len(keys) > MAX_EVENT_KEYS:
        return []
    if any(not isinstance(key, str) for key in keys):
        raise TypeError("entity labels must be strings")
    return sorted(keys)


def count_reference(events):
    counts = Counter()
    for event in events:
        for left, right in combinations(bounded_keys(event), 2):
            if ("::" in left) == ("::" in right):
                counts[left, right] += 1
    return dict(counts)
