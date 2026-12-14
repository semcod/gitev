import tempfile, unittest, json
from pathlib import Path
from uriops.refresh import refresh

class IncrementalTest(unittest.TestCase):
    def test_cache_and_split(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'src'; out=Path(d)/'out'
            for name in ('a','b'):
                p=root/'org'/name; p.mkdir(parents=True)
                (p/'pyproject.toml').write_text('[project.scripts]\nrun="pkg:main"\n')
            (root/'registry'/'fake').mkdir(parents=True)
            self.assertEqual(refresh(root,out)['rescanned'],['org/a','org/b'])
            self.assertEqual(refresh(root,out)['reused'],['org/a','org/b'])
            (root/'org'/'a'/'code.py').write_text('x=1')
            self.assertEqual(refresh(root,out)['rescanned'],['org/a'])
            (root/'org'/'a').rename(root/'org'/'c')
            result=refresh(root,out)
            self.assertEqual(result['rescanned'],['org/c'])
            self.assertEqual(result['delta']['projects_removed'],['org/a'])
            self.assertEqual(result['reused'],['org/b'])
            self.assertEqual(len(json.loads((out/'current.json').read_text())['records']),2)
