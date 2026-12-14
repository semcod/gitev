import tempfile
import unittest
import json
from pathlib import Path
from uriops.refresh import refresh

class RefreshTest(unittest.TestCase):
    def test_split_and_removal(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'workspace'; out=Path(t)/'registry'
            a=root/'org'/'old'; a.mkdir(parents=True)
            (a/'pyproject.toml').write_text('[project.scripts]\nrun="old:main"\n')
            first=refresh(root,out)
            self.assertEqual(len(first['delta']['added']),1)
            self.assertEqual(refresh(root,out)['revision'],first['revision'])
            b=a.with_name('new'); a.rename(b)
            second=refresh(root,out)
            self.assertEqual(len(second['delta']['removed']),1)
            self.assertEqual(len(second['delta']['added']),1)
            self.assertFalse(json.loads((out/'current.json').read_text())['records'][0]['execution_allowed'])
            (b/'pyproject.toml').write_text('invalid [')
            with self.assertRaises(RuntimeError): refresh(root,out)
            self.assertEqual(json.loads((out/'current.json').read_text())['revision'],second['revision'])
