#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/python -m pip install -e ./semcod/uriops -e './semcod/gitev[graph,property,animation,contracts]'
