import unittest,tempfile,subprocess
from pathlib import Path
from uriops import plan
class Test(unittest.TestCase):
 def test_plan(self):
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/'a'; b=Path(d)/'b'; a.mkdir(); b.mkdir()
   def git(*args): subprocess.run(['git',*args],cwd=a,check=True,capture_output=True)
   git('init'); (a/'x.py').write_text('x=1'); git('add','.'); git('-c','user.name=T','-c','user.email=t@example.org','commit','-m','init')
   r=plan(a,b,['x.py']); self.assertFalse(r['authorized']); self.assertEqual(len(r['files']),1); self.assertFalse((b/'x.py').exists())
   with self.assertRaises(ValueError): plan(a,b,['../x'])
