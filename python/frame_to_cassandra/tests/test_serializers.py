import unittest
from datetime import UTC
from decimal import Decimal
from uuid import UUID

import pandas as pd

from ..core.exceptions import FieldError
from ..sample_dataframes import make_products
from ..serializers.products import ProductSerializer


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.row = make_products(1).iloc[0].to_dict()

    def test_product_mapping_and_audit_fields(self):
        values = ProductSerializer.serialize(self.row)
        self.assertEqual(len(values), 30)
        self.assertEqual(values["model_name"], self.row["name"])
        self.assertEqual(values["product_id"], UUID(self.row["product_id"]))
        self.assertEqual(values["price_usd"], Decimal("699.99"))
        self.assertIsInstance(values["stock_quantity"], int)
        self.assertIsInstance(values["battery_capacity_wh"], float)
        self.assertEqual(values["revision_id"].version, 1)
        self.assertEqual(values["updated_at"].tzinfo, UTC)
        self.assertEqual(values["last_editor_ip"], "192.0.2.1")

    def test_sparse_input(self):
        row = {key: self.row[key] for key in ("product_id", "name", "price_usd")}
        row.update(unknown="ignored", stock_quantity=pd.NA, last_editor_ip="ignored")
        values = ProductSerializer.serialize(row)
        self.assertEqual(set(values), {"product_id", "model_name", "price_usd",
                                       "revision_id", "updated_at", "last_editor_ip"})
        self.assertEqual(values["last_editor_ip"], "192.0.2.1")

    def test_reject_invalid_input(self):
        for key, value in (("product_id", None), ("product_id", "bad"), ("name", " "),
                           ("price_usd", "bad"), ("price_usd", -1), ("stock_quantity", 1.5)):
            with self.subTest(key=key, value=value), self.assertRaises(FieldError) as error:
                ProductSerializer.serialize({**self.row, key: value})
            self.assertEqual(error.exception.column, "model_name" if key == "name" else key)

    def test_invalid_optional_fields(self):
        warnings = []
        values = ProductSerializer.serialize(
            dict(self.row, average_rating="unknown", image_urls="oops"), warnings=warnings
        )
        self.assertNotIn("average_rating", values)
        self.assertNotIn("image_urls", values)
        self.assertEqual([w.column for w in warnings], ["average_rating", "image_urls"])

    def test_sample_nulls(self):
        rows = [ProductSerializer.serialize(r) for r in make_products().to_dict("records")]
        self.assertEqual(sum("average_rating" not in r for r in rows), 10)
        self.assertEqual(sum("image_urls" not in r for r in rows), 9)
