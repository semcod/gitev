#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else "Python 3.11+ required")'
if [ -e .venv ]; then
    echo 'Existing .venv: remove or rename it explicitly before clean installation.' >&2
    exit 1
fi
python3 -m venv .venv
.venv/bin/python -m pip install -e ./semcod/uriops -e './semcod/gitev[graph,property,animation,contracts]'
.venv/bin/python -m pip check
