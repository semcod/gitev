from collections import Counter
from itertools import combinations
import random

import pytest

from refactor_kernels import count_cochanges


def original_gitev(events):
    pairs = Counter()
    for keys in events:
        if len(keys) <= 100:
            for left, right in combinations(sorted(keys), 2):
                if ("::" in left) == ("::" in right):
                    pairs[left, right] += 1
    return list(pairs.items())


@pytest.mark.parametrize("backend", ["reference", "rust"])
@pytest.mark.parametrize("batch_size", [1, 3, 256])
def test_native_matches_gitev_order_and_multiplicity(backend, batch_size):
    events = [[], ["repo/z.py"], ["z", "é", "z", "x::f", "z::g"],
              ["b", "a", "a", "x::f", "z::g"], ["é", "z"]]
    assert list(count_cochanges(iter(events), backend=backend,
                                batch_size=batch_size).items()) == original_gitev(events)


@pytest.mark.parametrize("backend", ["reference", "rust"])
def test_event_bound_and_empty_input(backend):
    events = [[str(index) for index in range(100)], [str(index) for index in range(101)]]
    assert list(count_cochanges(events, backend=backend).items()) == original_gitev(events)
    assert count_cochanges([], backend=backend) == {}


def test_randomized_parity():
    generator = random.Random(127)
    labels = [f"repo/{index}.py" for index in range(60)] + [f"repo/{index}.py::f" for index in range(60)]
    events = [generator.choices(labels, k=generator.randrange(110)) for _ in range(180)]
    expected = original_gitev(events)
    for backend in ("reference", "rust"):
        assert list(count_cochanges(events, backend=backend, batch_size=17).items()) == expected


@pytest.mark.parametrize("size", [0, -1, 4097, True, 1.5])
def test_invalid_batch_size(size):
    with pytest.raises((ValueError, TypeError)):
        count_cochanges([], batch_size=size)


@pytest.mark.parametrize("backend", ["reference", "rust"])
def test_invalid_event_type(backend):
    with pytest.raises(TypeError):
        count_cochanges(["not-an-event"], backend=backend)
    with pytest.raises(TypeError):
        count_cochanges([["a", 12]], backend=backend)


def test_native_verification_failure_is_not_reference_fallback(monkeypatch):
    import sorust

    def reject(_root):
        raise sorust.NativeArtifactError("invalid artifact")

    monkeypatch.setattr(sorust, 'verify_artifacts', reject)
    with pytest.raises(sorust.NativeArtifactError, match="invalid artifact"):
        count_cochanges([["a", "b"]])
