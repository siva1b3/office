import unittest
from random import Random

from data_generation.config_validator import GENERATORS
from data_generation.data_generator import DataGenerator


class BatchTests(unittest.TestCase):
    def sample(self, size):
        columns = {
            "id": GENERATORS["int"]("int", {"generator": "sequence"}, 1000),
            "price": GENERATORS["decimal"]("decimal", {
                "min": "10.00", "max": "20.00",
                "null_percentage": 10, "zero_percentage": 5,
                "outliers": {"percentage": 5, "min": "1.00", "max": "30.00"},
            }, 1000)
        }
        return list(DataGenerator(columns, ["id"], Random(1)).generate_batches(size))

    def test_partial_batch_and_totals(self):
        batches = self.sample(333)
        self.assertEqual([len(b) for b in batches], [333, 333, 333, 1])
        prices = [r["price"] for batch in batches for r in batch]
        self.assertEqual(prices.count(None), 100)
        self.assertEqual(prices.count(0), 50)
        self.assertEqual(sum(v is not None and 10 <= v <= 20 for v in prices), 800)
        self.assertEqual(sum(v is not None and (0 < v < 10 or v > 20) for v in prices), 50)
        self.assertEqual(prices, [r["price"] for b in self.sample(47) for r in b])

    def test_key_retries_do_not_advance_sequence(self):
        cols = {
            "id": GENERATORS["int"]("int", {"min": 1, "max": 20}, 18),
            "seq": GENERATORS["int"]("int", {"generator": "sequence"}, 18),
        }
        gen = DataGenerator(cols, ["id"], Random(1))
        rows = [row for b in gen.generate_batches(5) for row in b]
        self.assertEqual(len(set(r["id"] for r in rows)), 18)
        self.assertEqual([r["seq"] for r in rows], list(range(1, 19)))

    def test_key_exhaustion_is_bounded(self):
        col = GENERATORS["int"]("int", {"min": 1, "max": 1}, 2)
        with self.assertRaisesRegex(ValueError, "distinct"):
            list(DataGenerator({"id": col}, ["id"]).generate_batches(2))
