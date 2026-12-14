from gitev.semantic_duplication import fingerprints


def fp(s):
    return list(fingerprints(s.encode()))[0][2]


def test_renamed_positional_parameters():
    assert fp('def a(x, /): return x + 1') == fp('def b(y, /): return y + 1')
    assert fp('def a(x, /): return x + 1') != fp('def b(y, /): return y + 2')
    assert fp('def a(x, /): return x + z') != fp('def b(y, /): return y + x')


def test_unsupported_scope():
    for s in ['def a(x): return x', 'def a(x, /): return f(x)', 'def a(x, /):\n y=x\n return y']:
        assert list(fingerprints(s.encode())) == []
