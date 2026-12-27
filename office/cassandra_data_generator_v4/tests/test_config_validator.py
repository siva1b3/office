import unittest

import pandas as pd

from core.models import Relationship, TableJob
from data_generation.config_validator import TableConfigValidator


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame(
            [
                dict(
                    column_name="a",
                    column_kind="partition_key",
                    data_type="int",
                    is_primary_key=True,
                ),
                dict(
                    column_name="b", column_kind="clustering", data_type="text", is_primary_key=True
                ),
            ]
        )
        self.columns = {
            "a": {"min": 1, "max": 2},
            "b": {"generator": "choice", "values": ["a", "b", "c"]},
        }

    def validate(self, n=6):
        job = TableJob("test_01", "demo", None, n, self.columns)
        return TableConfigValidator().validate(self.frame, job)

    def test_composite_capacity(self):
        self.assertEqual(self.validate()[1], ("a", "b"))
        with self.assertRaisesRegex(ValueError, "at most 6"):
            self.validate(7)

    def test_null_setting_on_key(self):
        for name in self.columns:
            self.columns[name]["null_percentage"] = 0
            with self.assertRaisesRegex(ValueError, "primary keys"):
                self.validate()
            del self.columns[name]["null_percentage"]

    def test_unknown_column(self):
        self.columns["c"] = {}
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.validate()

    def test_missing_column(self):
        del self.columns["b"]
        with self.assertRaisesRegex(ValueError, "missing"):
            self.validate()

    def test_unsupported_type(self):
        self.frame.loc[1, "data_type"] = "counter"
        with self.assertRaisesRegex(ValueError, "demo.b"):
            self.validate()

    def test_geography_requires_text(self):
        self.columns["a"] = dict(generator="geographic", coordinate_type="latitude")
        with self.assertRaisesRegex(ValueError, r"test_01[.]demo[.]a: .*text"):
            self.validate()

    def test_geography_primary_key_capacity(self):
        self.columns["b"] = dict(
            generator="geographic",
            coordinate_type="latitude",
            min_latitude=0,
            max_latitude=2,
            decimal_places=0,
        )
        self.validate()
        with self.assertRaisesRegex(ValueError, "at most 6"):
            self.validate(7)
        self.columns["b"]["empty_percentage"] = 10
        with self.assertRaisesRegex(ValueError, "primary keys"):
            self.validate()

    def test_child_requires_exact_parent_key_and_matching_types(self):
        child = self.frame.copy()
        child["column_name"] = ["pa", "pb"]
        child.loc[2] = ["child_id", "clustering", "uuid", True]

        def validate(mapping, **extra):
            job = TableJob(
                "demo", "child", None, 200, {"child_id": {}, **extra}, Relationship(0, 100, mapping)
            )
            return TableConfigValidator().validate(child, job, self.frame)

        valid = {"a": "pa", "b": "pb"}
        rules, keys = validate(valid)
        self.assertEqual(list(rules), ["child_id"])
        self.assertEqual(keys, ("pa", "pb", "child_id"))
        for mapping in (
            {"a": "pa"},
            {"a": "pb", "b": "pa"},
            {"a": "pa", "b": "absent"},
            {"a": "pa", "other": "pb"},
        ):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                validate(mapping)
        with self.assertRaisesRegex(ValueError, "mapped columns"):
            validate(valid, pa={"min": 0, "max": 1})

    def test_sibling_key_must_distinguish_rows(self):
        job = TableJob("demo", "child", None, 12, {}, Relationship(0, 2, {"a": "a", "b": "b"}))
        with self.assertRaisesRegex(ValueError, "at most 1"):
            TableConfigValidator().validate(self.frame, job, self.frame)
