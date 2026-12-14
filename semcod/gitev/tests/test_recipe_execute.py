import pytest
from gitev.recipe_execute import move

def test_move(tmp_path):
    a=tmp_path/'a.py'; b=tmp_path/'b.py'; a.write_text('def f(x):\n    return x + 1\n\ndef g():\n    return 2\n')
    move(a,b,'f'); assert 'def f' not in a.read_text(); assert 'def f' in b.read_text()

def test_global_blocked(tmp_path):
    a=tmp_path/'a.py'; b=tmp_path/'b.py'; a.write_text('def f(x):\n    return x + GLOBAL\n')
    with pytest.raises(ValueError): move(a,b,'f')
    assert not b.exists()
