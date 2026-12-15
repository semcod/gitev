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

def test_move_pep585_for_loop_and_bitwise(tmp_path):
    a=tmp_path/'pd.py'; b=tmp_path/'usb_pd.py'
    a.write_text(
        'def max_power_w(pdos: list[dict[str, object]]) -> float:\n'
        '    best = 0.0\n'
        '    for p in pdos:\n'
        '        if "power_w" in p:\n'
        '            best = max(best, float(p["power_w"]))\n'
        '        elif "max_voltage_v" in p and "current_a" in p:\n'
        '            best = max(best, float(p["max_voltage_v"]) * float(p["current_a"]))\n'
        '    return round(best, 1)\n\n'
        'def decode_pdo(pdo: int) -> dict[str, object]:\n'
        '    kind = pdo >> 30\n'
        '    if kind == 0:\n'
        '        v, a = ((pdo >> 10) & 0x3FF) * 0.05, (pdo & 0x3FF) * 0.01\n'
        '        return {"type": "fixed", "voltage_v": round(v, 2), "current_a": round(a, 2)}\n'
        '    return {"type": "reserved", "raw": f"0x{pdo:08x}"}\n\n'
        'def keep_me() -> int:\n'
        '    return 1\n'
    )
    move(a, b, 'max_power_w')
    move(a, b, 'decode_pdo')
    assert 'def max_power_w' not in a.read_text() and 'def decode_pdo' not in a.read_text()
    out = b.read_text()
    assert 'def max_power_w' in out and 'def decode_pdo' in out

def test_move_blocks_custom_generic_annotation(tmp_path):
    a=tmp_path/'a.py'; b=tmp_path/'b.py'
    a.write_text('def f(x: list[CustomType]) -> int:\n    return 1\n')
    with pytest.raises(ValueError): move(a, b, 'f')
    assert not b.exists()

def test_move_allow_source_consumer_opt_in(tmp_path):
    a=tmp_path/'src.py'; b=tmp_path/'dst.py'
    src='def helper(x: str) -> str:\n    return x.strip()\n\ndef caller(x: str) -> str:\n    return helper(x)\n'
    a.write_text(src)
    with pytest.raises(ValueError): move(a, b, 'helper')
    assert not b.exists()
    move(a, b, 'helper', allow_source_consumer=True)
    assert 'def helper' not in a.read_text() and 'helper(x)' in a.read_text()
    assert 'def helper' in b.read_text()
