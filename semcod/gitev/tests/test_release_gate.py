from gitev.release_gate import review, REQUIRED
import pytest


def test_missing():
    assert review({})['missing_checks'] == list(REQUIRED)


def test_forged_pass_cannot_authorize():
    result = review({'checks': {k: {'status': 'PASS'} for k in REQUIRED}, 'production_ready': True})
    assert not result['missing_checks']
    assert not result['production_ready'] and not result['publication_authorized']


def test_invalid():
    with pytest.raises(ValueError):
        review({'checks': []})
