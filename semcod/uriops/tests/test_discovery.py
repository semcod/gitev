import tempfile, unittest, json
from pathlib import Path
from uriops.discovery import scan

class DiscoveryTest(unittest.TestCase):
    def test_static(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'semcod'/'demo'; p.mkdir(parents=True)
            (p/'pyproject.toml').write_text('[project.scripts]\nhello="demo:main"\n')
            (p/'openapi.json').write_text(json.dumps({'paths':{'/x':{'get':{},'post':{}}}}))
            (p/'Dockerfile').write_text('FROM python:3.11')
            a=scan(d); self.assertEqual(len(a['records']),4); self.assertEqual(a,scan(d)); self.assertTrue(all(not r['execution_allowed'] for r in a['records']))
    def test_invalid_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'org'/'repo'; p.mkdir(parents=True)
            (p/'pyproject.toml').write_text('[')
            (p/'package.json').symlink_to('/etc/passwd')
            a=scan(d); self.assertEqual(len(a['errors']),1); self.assertEqual(a['records'],[])
