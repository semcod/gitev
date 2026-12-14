import subprocess
from gitev.duplication import analyze


def test_cross_repo(tmp_path):
    for name in ('a', 'b', 'c'):
        repo = tmp_path / 'org' / name
        repo.mkdir(parents=True)
        def git(*args):
            subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)
        git('init')
        (repo / 'core.py').write_text('def parse(x):\n    return x + 1\n' if name != 'c' else 'def parse(x):\n    return x + 2\n')
        git('add', '.')
        git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'fixture')
        (repo / 'core.py').write_text('uncommitted change')
    result = analyze(tmp_path, 'org')
    assert result['files'] == 3
    assert result['unique_contents'] == 2
    assert {d['kind'] for d in result['duplicates']} == {'file', 'symbol'}
    assert all(d['projects'] == ['org/a', 'org/b'] for d in result['duplicates'])
    assert not result['execution_authorized']
