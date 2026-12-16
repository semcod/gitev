"""Pytest plugin for the optional-dependency matrix: ``-p gitev.slm.block``.

``GITEV_BLOCK_MODULES=doql,yaml`` makes those top-level packages unimportable, as if they
were not installed, so a check can exercise the fallback path. Modules already imported
are dropped from ``sys.modules`` first. Nothing else is changed.
"""
import os
import sys


class _Blocked:
    def __init__(self, names):
        self.names = names

    def find_spec(self, name, path=None, target=None):
        if name.partition(".")[0] in self.names:
            raise ModuleNotFoundError(f"No module named {name!r} (blocked by GitEv dependency matrix)", name=name)
        return None


def blocked():
    return frozenset(n for n in os.environ.get("GITEV_BLOCK_MODULES", "").split(",") if n)


def install(names):
    if not names or any(isinstance(f, _Blocked) for f in sys.meta_path):
        return
    for loaded in [m for m in sys.modules if m.partition(".")[0] in names]:
        del sys.modules[loaded]
    sys.meta_path.insert(0, _Blocked(frozenset(names)))


install(blocked())
