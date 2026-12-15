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


def test_skips_hidden_governance_files(tmp_path):
    for name in ('a', 'b'):
        repo = tmp_path / 'org' / name
        (repo / '.governance').mkdir(parents=True)
        (repo / 'core.py').write_text('def parse(x):\n    return x + 1\n')
        (repo / '.governance' / 'check.py').write_text('def gov():\n    return 1\n')
        (repo / 'wellmanifest_governance.py').write_text('def gov2():\n    return 2\n')
        subprocess.run(['git', '-C', str(repo), 'init'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c', 'user.email=t@e.invalid', 'commit', '-m', 'init'], check=True, capture_output=True)
    result = analyze(tmp_path, 'org')
    assert result['files'] == 2
    assert all(occ['path'] == 'core.py' for d in result['duplicates'] for occ in d['occurrences'])


def test_batch_reads_multiple_blobs_per_repo(tmp_path):
    for name in ('a', 'b'):
        repo = tmp_path / 'org' / name
        repo.mkdir(parents=True)
        (repo / 'm1.py').write_text('def shared(x):\n    return x + 1\n')
        (repo / 'm2.py').write_text('def shared(x):\n    return x + 1\n')
        (repo / 'uniq.py').write_text(f'def only_{name}(x):\n    return "{name}"\n')
        subprocess.run(['git', '-C', str(repo), 'init'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c', 'user.email=t@e.invalid', 'commit', '-m', 'init'], check=True, capture_output=True)
    result = analyze(tmp_path, 'org')
    assert result['files'] == 6
    assert result['parse_errors'] == []
    assert any(d['kind'] == 'symbol' and len(d['occurrences']) == 4 for d in result['duplicates'])
