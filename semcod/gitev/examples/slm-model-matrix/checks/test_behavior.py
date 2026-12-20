import unittest


class BehaviorTests(unittest.TestCase):
    def test_ticket_id(self):
        from logic import ticket_id

        self.assertEqual(ticket_id("ticket-9"), 9)
        self.assertEqual(ticket_id("ticket-007"), 7)
        self.assertIsNone(ticket_id("ticket-９"))
        self.assertIsNone(ticket_id(" ticket-9"))
        self.assertIsNone(ticket_id("ticket-9 "))
        self.assertIsNone(ticket_id("ticket-"))
        self.assertIsNone(ticket_id("ticket-9\n"))
        self.assertIsNone(ticket_id("other-9"))

    def test_parse_log(self):
        from logic import parse_log

        self.assertEqual(parse_log('a="one two" b=x=y'), {"a": "one two", "b": "x=y"})
        self.assertEqual(parse_log("a=1 a=2"), {"a": "2"})
        self.assertEqual(parse_log('empty= x="a=b c"'), {"empty": "", "x": "a=b c"})
        self.assertEqual(parse_log(""), {})

    def test_batches(self):
        from logic import batches

        self.assertEqual(batches([1, 2, 3], 2), [[1, 2], [3]])
        self.assertEqual(batches(iter([1, 2, 3, 4, 5]), 2), [[1, 2], [3, 4], [5]])
        self.assertEqual(batches(iter([]), 3), [])
        for bad_size in (0, -2):
            with self.assertRaises(ValueError):
                batches(iter([]), bad_size)

    def test_unique(self):
        from logic import unique

        self.assertEqual(unique([[1], [], [1]]), [[1], []])
        self.assertEqual(
            unique(x for x in [{"a": 1}, {"b": 2}, {"a": 1}]),
            [{"a": 1}, {"b": 2}],
        )
        self.assertEqual(unique([3, 1, 2, 1, 3]), [3, 1, 2])
        self.assertEqual(unique(iter([])), [])

    def test_retry_delay(self):
        from logic import retry_delay

        self.assertEqual(retry_delay(10**12, 1, 3), 3)
        self.assertEqual(retry_delay(8, 0, 10), 0)
        self.assertEqual(retry_delay(5, 4, 0), 0)
        self.assertEqual(retry_delay(0, 5, 10), 5)
        self.assertEqual(retry_delay(3, 2, 100), 16)
        self.assertEqual(retry_delay(4, 2, 20), 20)


if __name__ == "__main__":
    unittest.main()
