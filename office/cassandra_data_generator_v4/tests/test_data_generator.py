import unittest
from random import Random

from data_generation.data_generator import DataGenerator
from data_generation.generator_registry import GeneratorRegistry


class BatchTests(unittest.TestCase):
    def sample(self, size):
        columns = {
            "id": GeneratorRegistry().build("int", {"generator": "sequence"}, 1000),
            "price": GeneratorRegistry().build(
                "decimal",
                {
                    "min": "10.00",
                    "max": "20.00",
                    "null_percentage": 10,
                    "zero_percentage": 5,
                    "outliers": {"percentage": 5, "min": "1.00", "max": "30.00"},
                },
                1000,
            ),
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
            "id": GeneratorRegistry().build("int", {"min": 1, "max": 20}, 18),
            "seq": GeneratorRegistry().build("int", {"generator": "sequence"}, 18),
        }
        gen = DataGenerator(cols, ["id"], Random(1))
        rows = [row for b in gen.generate_batches(5) for row in b]
        self.assertEqual(len(set(r["id"] for r in rows)), 18)
        self.assertEqual([r["seq"] for r in rows], list(range(1, 19)))

    def test_key_exhaustion_is_bounded(self):
        col = GeneratorRegistry().build("int", {"min": 1, "max": 1}, 2)
        with self.assertRaisesRegex(ValueError, "distinct"):
            list(DataGenerator({"id": col}, ["id"]).generate_batches(2))

    def test_mapped_values_survive_batch_boundaries(self):
        cols = {
            "n": GeneratorRegistry().build("int", {"generator": "sequence"}, 10),
            "s": GeneratorRegistry().build(
                "text", {"generator": "fixed", "fixed_value": "x", "null_percentage": 30}, 10
            ),
        }
        gen = DataGenerator(cols, ["mapped", "n"], Random(1))
        groups = [({"mapped": "A"}, 4), ({"mapped": "B"}, 6)]
        batches = list(gen.generate_batches(3, groups))
        rows = [r for batch in batches for r in batch]
        self.assertEqual([len(b) for b in batches], [3, 3, 3, 1])
        self.assertEqual([r["mapped"] for r in rows], list("AAAABBBBBB"))
        self.assertEqual([r["n"] for r in rows], list(range(1, 11)))
        self.assertEqual(sum(r["s"] is None for r in rows), 3)

    def test_key_retry_never_changes_inherited_columns(self):
        cols = {"n": GeneratorRegistry().build("int", {"min": 1, "max": 10}, 20)}
        gen = DataGenerator(cols, ["mapped", "n"], Random(2))
        groups = [({"mapped": 123}, 10), ({"mapped": 456}, 10)]
        rows = [r for batch in gen.generate_batches(8, groups) for r in batch]
        self.assertEqual(
            {(r["mapped"], r["n"]) for r in rows},
            {(m, n) for m in (123, 456) for n in range(1, 11)},
        )
