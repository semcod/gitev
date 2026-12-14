import tempfile, subprocess, unittest, importlib.util
from pathlib import Path
from uriops.refactor import extract, rewrite_imports
class Extraction(unittest.TestCase):
    def test_real_git(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src=root/'source'; src.mkdir()
            def git(*args): return subprocess.check_output(['git','-C',str(src),*args])
            git('init','-q'); (src/'parser.py').write_text('def parse(s): return s.strip()\n'); git('add','.'); git('-c','user.name=Test','-c','user.email=test@example.org','commit','-qm','baseline')
            before=git('status','--porcelain'); result=extract(src,root/'candidate',['parser.py']); self.assertEqual((root/'candidate/parser.py').read_bytes(),(src/'parser.py').read_bytes()); self.assertEqual(before,git('status','--porcelain')); self.assertFalse(result['history_preserved']); print('Extraction benchmark ms:',result['elapsed_ms'])
            with self.assertRaises(ValueError): extract(src,root/'bad',['../parser.py'])
            self.assertFalse((root/'bad').exists())
    @unittest.skipUnless(importlib.util.find_spec('libcst'),'LibCST unavailable')
    def test_cst(self):
        self.assertEqual(rewrite_imports('from old.parser import parse # keep\n','old','new'),'from new.parser import parse # keep\n')
