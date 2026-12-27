import unittest
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from random import Random
from uuid import UUID

from core.config import ConfigManager
from data_generation.generator_registry import GeneratorRegistry
from data_generation.generators.utils import QuotaAllocator


def values(kind, rule, n=100):
    rng = Random(41)
    col = GeneratorRegistry().build(kind, rule, n)
    return [col.take(rng).draw(rng) for _ in range(n)]


class GeneratorTests(unittest.TestCase):
    def test_documented_examples(self):
        folder = Path(__file__).resolve().parents[1] / "docs/data_generation_rules/examples"
        examples = 0
        for file in folder.glob("*.yaml"):
            if file.stem == "parent_child_relationships":
                continue  # A complete insertion plan, tested in test_relationship_manager.
            kind = {"integer": "int", "geographic_coordinates": "text"}.get(file.stem, file.stem)
            for name, rule in ConfigManager.read_yaml(file)["columns"].items():
                with self.subTest(kind=kind, column=name):
                    self.assertEqual(len(values(kind, rule)), 100)
                    examples += 1
        self.assertEqual(examples, 32)

    def test_boolean_uses_non_null_base(self):
        items = values("boolean", {"null_percentage": 10, "true_percentage": 70})
        self.assertEqual([items.count(x) for x in (None, True, False)], [10, 63, 27])

    def test_integer_limits_and_sequence(self):
        for kind, bits in [("smallint", 16), ("int", 32), ("bigint", 64)]:
            bound = 2 ** (bits - 1)
            rule = dict(generator="sequence", start=bound - 1)
            self.assertEqual(values(kind, rule, 1), [bound - 1])
            with self.assertRaises(ValueError):
                values(kind, rule, 2)
            self.assertEqual(values(kind, {"min": -bound, "max": -bound}, 1), [-bound])

    def test_exact_decimal_and_extreme_values(self):
        price = "123456789123456789123456789123456789.19"
        result = values("decimal", dict(min=price, max=price), 1)[0]
        self.assertEqual(result, Decimal(price))
        self.assertEqual(result.as_tuple().exponent, -2)

    def test_sequence_and_empty_values(self):
        items = values(
            "text",
            dict(
                generator="sequence", pattern="siva_{:03d}", empty_percentage=5, null_percentage=10
            ),
        )
        self.assertEqual(items.count(None), 10)
        self.assertEqual(items.count(""), 5)
        self.assertEqual([s for s in items if s], [f"siva_{i:03d}" for i in range(1, 86)])

    def test_zero_exclusion(self):
        vals = values("int", {"min": -1, "max": 1, "zero_percentage": 0})
        self.assertEqual(set(vals), {-1, 1})

    def test_temporal_and_uuid_types(self):
        for kind, literal, expected in [
            ("date", "2024-02-29", date),
            ("time", "23:59:59", time),
            ("timestamp", "2026-01-01T00:00:00.123Z", datetime),
        ]:
            self.assertIsInstance(values(kind, {"min": literal, "max": literal}, 1)[0], expected)
        self.assertTrue(all(isinstance(v, UUID) and v.version == 4 for v in values("uuid", {})))

    def test_remainder_tie(self):
        self.assertEqual(QuotaAllocator.allocate(7, 10), [1, 6])
        self.assertEqual(QuotaAllocator.allocate(1, 50), [1, 0])
        self.assertEqual(QuotaAllocator.allocate(200, 0.5, 1.5), [1, 3, 196])

    def test_invalid_rules(self):
        for kind, rule in [
            ("int", dict(min=1, max=2, null_percentage=60, zero_percentage=45)),
            ("int", dict(min=1, max=2, outliers=dict(min=1, max=2, percentage=1))),
            ("int", dict(min=1, max=2, unique=True)),
            ("decimal", dict(min=0.1, max=2)),
            ("decimal", dict(min="0.123", max="1.00", decimal_places=2)),
            ("float", dict(min=1, max=1e40)),
            ("boolean", dict(generator="fixed", fixed_value="false")),
            ("boolean", dict(true_percentage=-2)),
            ("text", dict(generator="sequence", pattern="{.__class__}")),
            ("text", dict(generator="choice", values=[])),
            ("text", dict(min_length=3, max_length=1)),
            ("time", dict(min="23:00:00", max="01:00:00")),
            ("date", dict(generator="fixed", fixed_value="2025-02-29")),
            ("timestamp", dict(generator="fixed", fixed_value="2020-01-01")),
            ("uuid", dict(generator="fixed", fixed_value="wrong")),
        ]:
            with self.subTest(kind=kind, rule=rule), self.assertRaises(ValueError):
                values(kind, rule)
