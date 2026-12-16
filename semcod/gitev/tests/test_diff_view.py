import tempfile, subprocess, unittest
from pathlib import Path
from gitev.diff_view import read_diff, color
class DiffTest(unittest.TestCase):
    def test_real_git(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*args): subprocess.run(['git','-C',d,*args],check=True,capture_output=True)
            git('init'); git('config','user.email','test@example.invalid'); git('config','user.name','Test')
            p=Path(d)/'a.py'; p.write_text('def f(): return 1\n'); git('add','.'); git('commit','-m','baseline')
            p.write_text('def f(): return 2\n'); git('add','a.py'); p.write_text('def f(): return 3\n')
            lines=read_diff(d,'a.py'); self.assertIn('-def f(): return 1',lines); self.assertIn('+def f(): return 3',lines)
            self.assertEqual(color('+def f(): return 3'),1)
    def test_nested_sandbox_cannot_show_parent_changes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            def git(*args):
                subprocess.run(["git", "-C", d, *args], check=True, capture_output=True)
            git("init")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "--allow-empty", "-m", "baseline")
            (root / "outside.txt").write_text("parent-only")
            git("add", "outside.txt")
            sandbox = root / "candidate"
            sandbox.mkdir()
            self.assertIn("+parent-only", read_diff(root))
            self.assertIn("unavailable", read_diff(sandbox)[0])

    def test_missing(self):
        with tempfile.TemporaryDirectory() as d: self.assertIn('unavailable',read_diff(d)[0])
