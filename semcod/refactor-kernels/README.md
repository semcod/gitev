# Refactor kernels

Reusable, deterministic co-change evidence extracted from GitEv's `analyze`
function. The package counts how often a pair of files or functions changes in
the same commit. It performs no model inference, file modification, extraction,
or publication. Its result is an input to candidate ranking.

```python
from refactor_kernels import count_cochanges

events = [
    ["repo/a.py", "repo/b.py", "repo/a.py::run"],
    ["repo/b.py", "repo/a.py", "repo/a.py::run", "repo/b.py::load"],
]
assert count_cochanges(events) == {
    ("repo/a.py", "repo/b.py"): 2,
    ("repo/a.py::run", "repo/b.py::load"): 1,
}
```

Each event is sorted lexicographically. Events above 100 entities are skipped,
as in GitEv. File and function labels are counted separately (`::` identifies a
function). Repeated labels retain their original multiplicity. Result order is
the order in which the pairs first occurred. The API accepts a one-pass iterable
and processes bounded batches.

The default Rust backend checks the Sorust artifact manifest and ABI before
loading the library. `backend="reference"` explicitly selects the Python
reference algorithm (compiled by Cython in the wheel). Native artifact errors
are surfaced rather than silently switching algorithms.

## Building

Use the local Sorust wheel and its build dependencies in a dedicated venv.
Cargo builds from the included lockfile using Sorust's offline backend.

```bash
python -m pip install --no-index --find-links /path/to/approved-wheelhouse 'sorust[build]==0.1.0'
python -m build --no-isolation
python -m pip install --no-index --find-links /path/to/approved-wheelhouse dist/refactor_kernels-*.whl
python -m pytest -q
```

Run `python benchmarks/benchmark_cochange.py events.json` with JSON events from
GitEv `scan` to compare the original Python loop, reference and Rust paths.
Benchmark results depend on history sizes and graph density. Support alone
does not establish an extraction candidate's behavioral equivalence.

## Measured baseline

The first local qualification used 305 non-merge commits from GitEv
(`441b65b`), reDUP (`1b915ac`) and AlgItEx (`9d848fc`). There were 280
eligible events and 66,779 distinct pairs. Across 15 interleaved measurements
on CPython 3.13, the original loop took a median 65.4 ms and the Rust backend
43.7 ms, with identical ordered support counts. The median of paired speedups
was 1.65×. This measures pair aggregation after Git history and AST events
have been loaded; the original event collection took approximately 24.5 seconds.
No end-to-end speedup or automatic extraction approval follows from this
kernel benchmark.
