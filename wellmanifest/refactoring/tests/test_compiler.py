import unittest
from pathlib import Path
from compiler import compile_plan, menu
SOURCE=(Path(__file__).parents[1]/'examples/extract.refactor').read_text()
class CompilerTests(unittest.TestCase):
    def test_compile(self):
        p=compile_plan(SOURCE); self.assertEqual(len(p['steps']),8); self.assertFalse(p['execution_authorized'])
    def test_unknown(self):
        with self.assertRaises(ValueError): compile_plan(SOURCE.replace('observe.scan','shell.exec'))
    def test_forward(self):
        with self.assertRaises(ValueError): compile_plan(SOURCE.replace('AFTER scan','AFTER tests',1))
    def test_duplicate(self):
        with self.assertRaises(ValueError): compile_plan(SOURCE.replace('STEP graph','STEP scan'))
    def test_end(self):
        with self.assertRaises(ValueError): compile_plan(SOURCE+'STEP x observe.scan\n')
    def test_menu(self):
        p=compile_plan(SOURCE); m=menu(p,{'scan'},{'observe.baseline'},p['registry_revision']); self.assertEqual([s['id'] for s in m['candidates']],['baseline']); self.assertFalse(m['execution_authorized'])
    def test_stale(self):
        with self.assertRaises(ValueError): menu(compile_plan(SOURCE),set(),set(),'old')
    def test_empty(self):
        p=compile_plan(SOURCE); self.assertEqual(menu(p,set(),set(),p['registry_revision'])['grammar'],'root ::= "STOP"')
