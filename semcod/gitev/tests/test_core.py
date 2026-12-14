import unittest,tempfile,pathlib,subprocess
from gitev import scan,analyze,symbols
class Test(unittest.TestCase):
 def test_history(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)
   def g(*a): subprocess.run(['git','-C',d,*a],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   g('init'); g('config','user.email','test@example.org'); g('config','user.name','Test')
   for i in range(6):
    for name in ('a','b'): (p/(name+'.py')).write_text(f'def run():\n    return {i}\n')
    g('add','.'); g('commit','-m',str(i))
   (p/'other.py').write_text('x=1'); g('add','.'); g('commit','-m','unrelated')
   r=analyze(list(scan(p))); self.assertEqual(r['commits'],7); self.assertTrue(r['coupling']); self.assertTrue(any(x['entity'].endswith('a.py::run') and x['changes']==6 for x in r['hotspots']))
 def test_ast(self): self.assertEqual(symbols('def a():\n return 1'),symbols('def a():\n # comment\n return 1'))
