import unittest
from gitev.repair_loop import rewrite

class RepairTests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(rewrite('from old.core import parse as p\n# from old.core import x\n','old.core','new.core'),('from new.core import parse as p\n# from old.core import x\n',1))
    def test_relative(self):
        self.assertEqual(rewrite('from .old import x\n','old','new')[1],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): rewrite('from old import x\n','old','bad-name')
    def test_multiline(self):
        with self.assertRaises(ValueError): rewrite('from old import (\n x,\n)\n','old','new')
