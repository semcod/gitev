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
    def test_relative_explicit_with_symbol_filter(self):
        src = (
            'from .utils import (\n'
            '    readable_id,\n'
            ')\n\n'
            'def export():\n'
            '    from .utils import module_of\n'
            '    return module_of("a.b.c")\n'
        )
        updated, count = rewrite(src, '.utils', 'code2graph.module_utils', symbol='module_of')
        self.assertEqual(count, 1)
        self.assertIn('from .utils import (\n    readable_id,\n)', updated)
        self.assertIn('    from code2graph.module_utils import module_of\n', updated)
    def test_relative_multi_symbol_split(self):
        updated, count = rewrite('def f():\n    from .pd import decode_pdo, max_power_w as mpw\n', '.pd', 'fixop.usb_pd', symbol='max_power_w')
        self.assertEqual((updated, count), ('def f():\n    from .pd import decode_pdo\n    from fixop.usb_pd import max_power_w as mpw\n', 1))
