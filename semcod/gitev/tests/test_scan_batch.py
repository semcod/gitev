"""Regression coverage for history scans on real Git objects."""
import subprocess

from gitev import scan, symbols


def test_scan_batches_by_commit_and_preserves_parser_inputs(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.check_output(
            ['git', '-C', str(tmp_path), '-c', 'user.name=Test',
             '-c', 'user.email=test@example.invalid', '-c', 'commit.gpgsign=false', *args]
        )

    git('init', '-q')
    source = 'def f(): return 1\n'
    for name in ('a.py', 'b.py', 'old name.py'):
        (tmp_path / name).write_text(source)
    (tmp_path / 'old name.py').write_text('def renamed(): pass\n')
    git('add', '.')
    git('commit', '-qm', 'initial')
    (tmp_path / 'old name.py').rename(tmp_path / 'new\nname.py')
    (tmp_path / 'a.py').write_text('def f(): return 2\n')
    (tmp_path / 'b.py').unlink()
    (tmp_path / 'added.py').write_bytes(b'# \xff\ndef g(): pass\n')
    git('add', '-A')
    git('commit', '-qm', 'change')
    (tmp_path / 'only.rs').touch()
    git('add', '.')
    git('commit', '-qm', 'non-python')

    calls = []
    real_run = subprocess.run

    def trace(cmd, **kwargs):
        calls.append((cmd[3], kwargs.get('input')))
        return real_run(cmd, **kwargs)

    monkeypatch.setattr(subprocess, 'run', trace)
    inputs = []

    def parse(text):
        inputs.append(text)
        return symbols(text)

    initial, changed, other = scan(tmp_path, symbol_parser=parse)
    assert len(initial['entities']) == 6
    assert changed['entities'] == sorted([
        'a.py', 'a.py::f', 'added.py', 'added.py::g', 'b.py', 'b.py::f', 'new\nname.py'
    ])
    assert other['entities'] == ['only.rs']
    assert inputs[:3] == [source, source, 'def renamed(): pass\n']
    assert inputs.count('') == 2
    assert '# \ufffd\ndef g(): pass\n' in inputs
    assert [len(data.splitlines()) for op, data in calls if op == 'cat-file'] == [2, 4]
    assert all(op != 'show' for op, _ in calls)
