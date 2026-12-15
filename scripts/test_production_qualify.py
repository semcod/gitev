import pytest
from production_qualify import run, ROOT

def test_invalid_output():
    with pytest.raises(ValueError): run(ROOT/'bad', 'invalid')

def test_invalid_timeout(tmp_path):
    with pytest.raises(ValueError): run(tmp_path/'out', 'invalid', timeout=0)
