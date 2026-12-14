import tempfile
import unittest
from pathlib import Path
from uriops.runtime import experiment

class Store:
    def __init__(self,path): pass
    def close(self): pass
class Bus:
    def __init__(self,store): pass
    def close(self): pass
    def register_handler(self,uri,handler,**kw): self.handler=handler
    def call(self,uri,args,**kw):
        return {'result':self.handler(args,None),'plan_event_id':'p','log_event_id':'l'}
class Broken(Bus):
    def call(self,*args,**kw):
        super().call(*args,**kw); return {}
class RuntimeTests(unittest.TestCase):
    def test_move(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'run'; r=experiment(p,runtime=(Bus,Store))
            self.assertEqual(r['result']['fixture_tests'],21)
            self.assertNotIn('def parse', (p/'semcod/project-a/core.py').read_text())
            self.assertFalse(r['result']['publication_authorized'])
    def test_restore(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'run'
            with self.assertRaises(RuntimeError): experiment(p,runtime=(Broken,Store))
            self.assertIn('def parse',(p/'semcod/project-a/core.py').read_text())
            self.assertFalse((p/'semcod/parser/core.py').exists())
    def test_existing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError): experiment(d,runtime=(Bus,Store))
