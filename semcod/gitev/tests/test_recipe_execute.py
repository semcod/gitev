import pytest
from gitev.recipe_execute import move

def test_move(tmp_path):
    a=tmp_path/'a.py'; b=tmp_path/'b.py'; a.write_text('def f(x):\n    return x + 1\n\ndef g():\n    return 2\n')
    move(a,b,'f'); assert 'def f' not in a.read_text(); assert 'def f' in b.read_text()

def test_global_blocked(tmp_path):
    a=tmp_path/'a.py'; b=tmp_path/'b.py'; a.write_text('def f(x):\n    return x + GLOBAL\n')
    with pytest.raises(ValueError): move(a,b,'f')
    assert not b.exists()

def test_move_typed_pure_function(tmp_path):
    a=tmp_path/'utils.py'; b=tmp_path/'module_utils.py'
    a.write_text(
        'def module_of(func_name: str) -> str:\n'
        '    """Extract module name."""\n'
        '    parts = func_name.split(".")\n'
        '    if len(parts) >= 3:\n'
        '        return ".".join(parts[:2])\n'
        '    if len(parts) == 2:\n'
        '        return parts[0]\n'
        '    return parts[0] if parts else "unknown"\n\n'
        'def other() -> int:\n'
        '    return 1\n'
    )
    move(a, b, 'module_of')
    assert 'def module_of' not in a.read_text()
    assert 'def module_of' in b.read_text()

def test_move_blocks_unsafe_builtin_and_dunder(tmp_path):
    a=tmp_path/'a.py'; b=tmp_path/'b.py'
    for bad in (
        'def f(x: str) -> str:\n    return open(x).read()\n',
        'def f(x: str) -> str:\n    return str(x.__class__)\n',
        'def f(x: CustomType) -> int:\n    return 1\n',
    ):
        a.write_text(bad)
        with pytest.raises(ValueError): move(a, b, 'f')
        assert not b.exists()
