import unittest
from consumer import parse
class Contract(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse(), 1)
