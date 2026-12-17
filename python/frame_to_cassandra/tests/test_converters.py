import unittest
from datetime import date, time
from decimal import Decimal
from uuid import uuid4

from cassandra.util import Duration

from ..core import converters as c


class ConverterTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(c.integer()(15.0), 15)
        self.assertEqual(c.integer(64)("9223372036854775807"), 2**63 - 1)
        self.assertEqual(c.decimal_value("950.50"), Decimal("950.50"))
        self.assertIsInstance(c.floating(4), float)
        self.assertFalse(c.boolean("false"))

    def test_reject_lossy_or_invalid_values(self):
        cases = [
            (c.integer(), 1.5), (c.integer(8), 128), (c.integer(16), -32769),
            (c.decimal_value, "bad"), (c.floating, "inf"), (c.boolean, "nope"),
            (c.time_uuid, uuid4()), (c.text_list, "front.jpg"),
            (c.sequence(3, c.floating), [1, 2]), (c.text_map, {"os": None}),
        ]
        for convert, value in cases:
            with self.subTest(value=value), self.assertRaises(ValueError):
                convert(value)

    def test_dates_and_collections(self):
        self.assertEqual(c.timestamp("2025-01-01T05:00:00+05:00"), c.timestamp("2025-01-01T00:00:00"))
        self.assertEqual(c.date_value("2025-01-01"), date(2025, 1, 1))
        self.assertEqual(c.time_value("16:30:00"), time(16, 30))
        self.assertEqual(c.month_duration("24mo"), Duration(months=24))
        self.assertEqual(c.text_set(["USB", "USB"]), {"USB"})
        self.assertEqual(c.sequence(3, c.floating)([1, "2", 3.5]), [1.0, 2.0, 3.5])
