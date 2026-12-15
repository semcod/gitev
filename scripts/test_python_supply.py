from types import SimpleNamespace
import subprocess
import sys
from pathlib import Path
from python_supply import inventory

ROOT = Path(__file__).resolve().parents[1]

def dist(name, version, requires=()):
    return SimpleNamespace(metadata={'Name': name}, version=version, requires=requires)

def test_edges():
    r = inventory([dist('A', '1', ['B>=2']), dist('B', '2')])
    assert r['sbom']['dependencies'][0]['dependsOn'] == ['pkg:pypi/b@2']
    assert not r['findings'] and not r['production_ready']

def test_missing():
    assert inventory([dist('A', '1', ['B>=2'])])['findings']

def test_duplicate():
    assert inventory([dist('A_B', '1'), dist('a-b', '2')])['findings']

def test_marker():
    assert not inventory([dist('A', '1', ['B; extra == "test"'])])['findings']

def test_missing_name():
    r = inventory([SimpleNamespace(metadata={}, version='1.0', requires=())])
    assert r['findings'] == [{'package': '<missing>', 'reason': 'missing_name'}]

def test_cli_creates_parent_and_exits_one(tmp_path):
    out = tmp_path / 'nested' / 'supply.json'
    proc = subprocess.run([sys.executable, str(ROOT / 'scripts/python_supply.py'), '--out', str(out)], capture_output=True, text=True)
    assert proc.returncode == 1 and out.is_file()
