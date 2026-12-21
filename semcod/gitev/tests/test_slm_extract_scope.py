"""Refuse shared-cell and partial-assignment changes before creating output."""

import hashlib
import textwrap

import pytest
from gitev.slm.extract import extract
from gitev.slm.slices import address


def extract_lines(tmp_path, source, first, last):
    data = textwrap.dedent(source).lstrip().encode()
    (tmp_path / "source.py").write_bytes(data)
    target = address("source.py", hashlib.sha256(data).hexdigest(), first, last)
    extract(tmp_path, tmp_path / "out", [(target, "_step")])


def refused(tmp_path, source, first, last, reason):
    with pytest.raises(ValueError, match=reason):
        extract_lines(tmp_path, source, first, last)
    assert not (tmp_path / "out").exists()


def equivalent(tmp_path, source, first, last):
    extract_lines(tmp_path, source, first, last)
    results = []
    for side in ("baseline", "candidate"):
        namespace = {}
        data = (tmp_path / "out" / side / "source.py").read_bytes()
        exec(compile(data, "source.py", "exec"), namespace)  # noqa: S102 - fixed test literals only
        results.append([namespace["calc"](flag) for flag in (False, True)])
    assert results[0] == results[1]


LATE = """\
def calc(flag):
    count = 1
    read = lambda: count
    if flag:
        count = 2
    return read()
"""
NESTED = LATE.replace("read = lambda: count", "def read():\n        return count")


@pytest.mark.parametrize("source,first,last", [
    (LATE, 3, 3),
    (LATE, 4, 5),
    (LATE.replace("count = 2", "[count := i for i in range(3)]"), 3, 3),
    (LATE.replace("count = 2", "tuple(count := i for i in range(3))"), 2, 3),
    (LATE.replace("if flag:\n        count = 2", "match flag:\n        case count: pass"), 4, 5),
    (LATE.replace("if flag:\n        count = 2", "match [flag]:\n        case [*count]: pass"), 4, 5),
    (LATE.replace("if flag:\n        count = 2", "match {}:\n        case {**count}: pass"), 4, 5),
    (NESTED, 3, 4),
    (NESTED, 5, 6),
    (LATE.replace("count = 2", "count += 1"), 3, 3),
    (LATE.replace("count = 2", "del count"), 3, 3),
    (LATE.replace("read = lambda: count", "read = (count for i in [1])")
     .replace("return read()", "return next(read)"), 3, 3),
    (LATE.replace("count = 2", "count = 2\n        return read()"), 4, 6),
])
def test_shared_cell_changes(tmp_path, source, first, last):
    refused(tmp_path, source, first, last, "closure")


def test_writer_lives_in_another_closure(tmp_path):
    source = """
    def calc(flag):
        count = 1
        def inc():
            nonlocal count
            count += 1
        read = lambda: count
        if flag:
            inc()
        return read()
    """
    refused(tmp_path, source, 6, 6, "closure")


@pytest.mark.parametrize("source,first,last", [
    (LATE.replace("count = 2", "other = 2"), 3, 3),
    (NESTED.replace("count = 2", "other = 2"), 3, 4),
    (LATE.replace("lambda: count", "lambda count=count: count"), 3, 3),
    (LATE.replace("lambda: count", "lambda count=5: count"), 3, 3),
    (LATE, 3, 5),
    (NESTED, 3, 6),
    (LATE.replace("lambda: count", "[count for _ in range(2)]").replace("read()", "read"), 3, 3),
])
def test_stable_and_local_cells_are_still_extractable(tmp_path, source, first, last):
    equivalent(tmp_path, source, first, last)


@pytest.mark.parametrize("first,last", [(2, 2), (3, 5)])
def test_method_reads_enclosing_binding_even_with_same_named_class_attribute(tmp_path, first, last):
    source = """
    def calc(flag):
        count = int(flag)
        class Local:
            count = 9
            def read(): return count
        return Local.read()
    """
    equivalent(tmp_path, source, first, last)


@pytest.mark.parametrize("first,last", [(2, 2), (3, 3), (3, 4)])
def test_nested_function_annotation_can_read_outer_binding(tmp_path, first, last):
    source = """
    def calc(flag):
        kind = int if flag else str
        def convert(value: kind) -> kind: return value
        kind = bytes
        return convert(1)
    """
    equivalent(tmp_path, source, first, last)


SUPPRESS = """\
from contextlib import suppress

def calc(fail):
    state = 0
    with suppress(ValueError):
        state = 1
        if fail:
            raise ValueError("skip")
        state = 2
    return state
"""
CUSTOM = SUPPRESS.replace(
    "from contextlib import suppress",
    "class Guard:\n    def __enter__(self): return self\n    def __exit__(self, tp, value, tb): return tp is ValueError",
).replace("suppress(ValueError)", "Guard()")


@pytest.mark.parametrize("source,first,last", [
    (SUPPRESS, 6, 9),
    (CUSTOM, 8, 11),
    (SUPPRESS, 6, 8),  # A later overwrite inside 'with' is skipped on failure.
    (SUPPRESS.replace("state = 1", "state += 1"), 6, 9),
    (SUPPRESS.replace("raise ValueError(\"skip\")", "int('bad')"), 6, 9),
    (SUPPRESS.replace("    return state", "    return state + 1"), 6, 8),
    (SUPPRESS.replace("suppress(ValueError)", "suppress(ValueError), suppress(TypeError)"), 6, 9),
    (SUPPRESS.replace("def calc", "def open(): return suppress(ValueError)\n\ndef calc")
     .replace("with suppress(ValueError):", "with open():"), 8, 11),
])
def test_partial_results_would_be_lost(tmp_path, source, first, last):
    refused(tmp_path, source, first, last, "suppress")


@pytest.mark.parametrize("source,first,last", [
    (SUPPRESS.replace("        state = 1\n", ""), 6, 8),
    (CUSTOM.replace("        state = 1\n", ""), 8, 10),
    (SUPPRESS.replace("    return state", "    return fail"), 6, 9),
    (SUPPRESS, 6, 6),
    (SUPPRESS.replace("        state = 1\n", ""), 4, 4),  # Value still live before with.
    (SUPPRESS.replace("        state = 1\n", ""), 5, 8),  # Whole with needs previous state.
    (SUPPRESS.replace("        state = 1\n", ""), 5, 9),  # Read after with in the helper.
    (SUPPRESS.replace("state = 1", "state = int('bad') if fail else 1"), 5, 9),
])
def test_suppression_with_no_partial_observable_writes(tmp_path, source, first, last):
    equivalent(tmp_path, source, first, last)


NULLCONTEXT_MODULE = """\
import contextlib

def calc(flag):
    base = 50 if flag else -5
    with contextlib.nullcontext():
        if base < 0:
            adjusted = 0
        elif base > 100:
            adjusted = 100
        else:
            adjusted = base
    return adjusted + 1
"""

NULLCONTEXT_DIRECT = """\
from contextlib import nullcontext

def calc(flag):
    base = 50 if flag else -5
    with nullcontext():
        if base < 0:
            adjusted = 0
        else:
            adjusted = base
    return adjusted + 1
"""


@pytest.mark.parametrize("source,first,last", [
    (NULLCONTEXT_MODULE, 5, 11),
    (NULLCONTEXT_MODULE, 6, 11),
    (NULLCONTEXT_DIRECT, 5, 9),
    (NULLCONTEXT_DIRECT, 6, 9),
])
def test_unshadowed_nullcontext_preserves_definite_bindings(tmp_path, source, first, last):
    equivalent(tmp_path, source, first, last)


def test_shadowed_or_mutated_nullcontext_remains_refused(tmp_path):
    shadowed_module = NULLCONTEXT_MODULE.replace(
        "def calc(flag):",
        "def calc(flag):\n    contextlib = object()",
    )
    refused(tmp_path, shadowed_module, 6, 12, "some paths")

    patched_attr = NULLCONTEXT_MODULE.replace(
        "def calc(flag):",
        "def helper():\n    contextlib.nullcontext = object\n\ndef calc(flag):",
    )
    refused(tmp_path, patched_attr, 8, 14, "some paths")

    shadowed_direct = NULLCONTEXT_DIRECT.replace(
        "def calc(flag):",
        "def nullcontext(): return object()\n\ndef calc(flag):",
    )
    refused(tmp_path, shadowed_direct, 7, 11, "some paths")
