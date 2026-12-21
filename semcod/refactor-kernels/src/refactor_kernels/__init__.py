"""Deterministic, ordered co-change evidence for refactoring candidates."""

from collections import Counter
import ctypes
import importlib
from importlib.machinery import ExtensionFileLoader
from importlib.util import find_spec
from itertools import islice
import operator
from pathlib import Path
import struct

class _PairCount(ctypes.Structure):
    _fields_ = [("left", ctypes.c_uint32), ("right", ctypes.c_uint32),
                ("support", ctypes.c_uint64)]


class _PairBuffer(ctypes.Structure):
    _fields_ = [("items", ctypes.POINTER(_PairCount)), ("len", ctypes.c_size_t)]


def _reference_module():
    root = Path(__file__).parent
    name = __name__ + "._reference"
    spec = find_spec(name)
    compiled = spec is not None and isinstance(spec.loader, ExtensionFileLoader)
    manifest = None
    if compiled or (root / "sorust-artifacts.json").exists():
        from sorust import NativeArtifactError, verify_artifacts

        manifest = verify_artifacts(root)
        extensions = {(root / item["path"]).resolve() for item in manifest["artifacts"]
                      if item["kind"] == "python-extension"}
        if not compiled or not spec.origin or Path(spec.origin).resolve() not in extensions:
            raise NativeArtifactError("verified refactor-kernels reference extension required")
    return importlib.import_module(name), manifest


def _kernel(manifest):
    from sorust import NativeArtifactError, verify_artifacts

    root = Path(__file__).parent
    if manifest is None:
        manifest = verify_artifacts(root)
    if manifest.get("package") != __name__:
        raise NativeArtifactError("unexpected refactor-kernels artifact package")
    library = next(item for item in manifest["artifacts"] if item["kind"] == "rust-cdylib")
    try:
        native = ctypes.CDLL(str(root / library["path"]))
        version = native.refactor_kernel_abi_version_v1
        version.argtypes = []
        version.restype = ctypes.c_uint32
        if version() != 1:
            raise NativeArtifactError("unsupported refactor-kernels ABI")
        count = native.refactor_count_pairs_v1
        count.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_size_t,
                          ctypes.POINTER(ctypes.c_size_t), ctypes.c_size_t,
                          ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t,
                          ctypes.POINTER(_PairBuffer)]
        count.restype = ctypes.c_int32
        free = native.refactor_free_pairs_v1
        free.argtypes = [ctypes.POINTER(_PairCount), ctypes.c_size_t]
        free.restype = None
    except (OSError, AttributeError) as error:
        raise NativeArtifactError("refactor-kernels native ABI unavailable") from error
    return native, count, free


def _count_batch(events, kernel, counts, bounded_keys):
    from sorust import NativeArtifactError

    _, count, free = kernel
    labels = []
    ids = {}
    keys = []
    offsets = [0]
    kinds = []
    for event in events:
        for label in bounded_keys(event):
            if label not in ids:
                ids[label] = len(labels)
                labels.append(label)
                kinds.append(int("::" in label))
            keys.append(ids[label])
        offsets.append(len(keys))
    if not keys:
        return
    key_buffer = (ctypes.c_uint32 * len(keys))(*keys)
    offset_buffer = (ctypes.c_size_t * len(offsets))(*offsets)
    kind_buffer = (ctypes.c_uint8 * len(kinds))(*kinds)
    output = _PairBuffer()
    try:
        status = count(key_buffer, len(keys), offset_buffer, len(offsets),
                       kind_buffer, len(kinds), ctypes.byref(output))
        if status != 0:
            raise NativeArtifactError(f"co-change kernel rejected batch (status {status})")
        layout = struct.Struct("=IIQ")
        if layout.size != ctypes.sizeof(_PairCount):
            raise NativeArtifactError("unsupported refactor-kernels pair layout")
        # Copy the contiguous output once, then decode its fixed-width rows in
        # CPython's struct iterator instead of making a ctypes object per pair.
        payload = ctypes.string_at(output.items, output.len * layout.size) if output.len else b""
        counts.update({(labels[left], labels[right]): support
                       for left, right, support in layout.iter_unpack(payload)})
    finally:
        free(output.items, output.len)


def count_cochanges(events, *, backend="rust", batch_size=256):
    """Return ordered support counts keyed by (left, right) entity label.

    Match GitEv's current pair semantics: skip events above 100 entities,
    preserve duplicate labels, sort each event lexically, and count only
    file/file or symbol/symbol pairs. First encounter determines result order.
    The reference backend is explicit; a damaged native artifact is an error.
    """
    if isinstance(batch_size, bool):
        raise TypeError("batch_size must be an integer")
    size = operator.index(batch_size)
    if not 1 <= size <= 4096:
        raise ValueError("batch_size must be between 1 and 4096")
    if backend not in {"rust", "reference"}:
        raise ValueError("backend must be 'rust' or 'reference'")
    reference, manifest = _reference_module()
    if backend == "reference":
        return reference.count_reference(events)
    kernel = _kernel(manifest)
    counts = Counter()
    source = iter(events)
    while batch := list(islice(source, size)):
        _count_batch(batch, kernel, counts, reference.bounded_keys)
    return dict(counts)
