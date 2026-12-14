from gitev.self_benchmark import benchmark


def test_self_benchmark(tmp_path):
    for project in ('gitev','uriops'):
        p = tmp_path / 'semcod' / project / project
        p.mkdir(parents=True)
        (p / 'core.py').write_text('def f(x):\n    return x + 1\n')
    r = benchmark(tmp_path)
    assert r['modules'] == 1
    assert r['functions'] == 1
    assert len(r['duplicate_groups']) == 1
    assert not r['execution_authorized']
    assert r['audit']['history_status'] == 'unavailable'
    (tmp_path / 'semcod/uriops/uriops/core.py').write_text('def f(x):\n    return x + 2\n')
    assert not benchmark(tmp_path)['duplicate_groups']
