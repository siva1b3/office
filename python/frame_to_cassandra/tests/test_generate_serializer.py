import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

from ..generate_serializer import generate_serializer


PRICES = """
-- One price per store, brand and SKU
CREATE TABLE IF NOT EXISTS catalog_demo.store_prices (
    store_id int,
    brand text,
    sku text,
    product_id uuid,
    model_name text,
    list_price_usd decimal,
    sale_price_usd decimal,
    sale_starts_at timestamp,
    sale_ends_at timestamp,
    updated_at timestamp,
    PRIMARY KEY (store_id, brand, sku)
);
"""


class GeneratorTests(unittest.TestCase):
    def test_fields_depend_only_on_types_and_primary_key(self):
        code = generate_serializer(PRICES)
        self.assertIn("class StorePriceSerializer(Serializer):", code)
        self.assertIn('primary_key = ("store_id", "brand", "sku")', code)
        self.assertIn('"store_id": Field(c.integer(), required=True)', code)
        self.assertIn('"brand": Field(c.text, required=True)', code)
        self.assertIn('"sku": Field(c.text, required=True)', code)
        self.assertEqual(code.count("required=True"), 3)
        self.assertIn('"product_id": Field(c.uuid_value)', code)
        self.assertIn('"list_price_usd": Field(c.decimal_value)', code)
        self.assertIn('"sale_price_usd": Field(c.decimal_value)', code)
        self.assertIn('"updated_at": Field(c.timestamp)', code)
        for option in ("validate=", "default=", "fixed=", "skip_invalid=", "source="):
            self.assertNotIn(option, code)
        other = generate_serializer(PRICES.replace("catalog_demo.store_prices", "office.quotes"))
        self.assertEqual(code.split("    fields:")[1], other.split("    fields:")[1])

    def test_composite_partition_and_collections(self):
        code = generate_serializer("""
            CREATE TABLE events (
                tenant uuid, region text, ts timestamp,
                attrs map<text, text>, /* comment, */ dimensions vector<float, 3>,
                resolution frozen<tuple<int, int>>,
                PRIMARY KEY ((tenant, region), ts)
            ) WITH CLUSTERING ORDER BY (ts DESC);
        """)
        self.assertIn('primary_key = ("tenant", "region", "ts")', code)
        self.assertIn('"tenant": Field(c.uuid_value, required=True)', code)
        self.assertIn('"region": Field(c.text, required=True)', code)
        self.assertIn('"ts": Field(c.timestamp, required=True)', code)
        self.assertIn('Field(c.text_map)', code)
        self.assertIn('Field(c.sequence(3, c.floating))', code)
        self.assertIn('tuple(c.sequence(2, c.integer())(v))', code)

    def test_multi_table_input(self):
        script = PRICES + """
            CREATE TABLE other.store_prices ("ID" uuid PRIMARY KEY)
            WITH comment = 'ignore CREATE TABLE bad (id int)';
        """
        with self.assertRaisesRegex(ValueError, "Multiple tables"):
            generate_serializer(script)
        code = generate_serializer(script, table="other.store_prices", class_name="PriceRow")
        self.assertIn("class PriceRow(Serializer):", code)
        self.assertIn('primary_key = ("ID",)', code)
        self.assertIn('"ID": Field(c.uuid_value, required=True)', code)
        self.assertNotIn("sale_price_usd", code)

    def test_invalid_input(self):
        for fields in ("id int", "id int PRIMARY KEY, id text", "id int, PRIMARY KEY (bad)",
                       "id int PRIMARY KEY, val counter", "id int PRIMARY KEY, val list<unknown>"):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                generate_serializer(f"CREATE TABLE demo ({fields});")

    def test_cli_preserves_existing_file(self):
        script = Path(__file__).resolve().parents[1] / "generate_serializer.py"
        with TemporaryDirectory() as directory:
            target = Path(directory) / "out.py"
            cmd = [sys.executable, str(script), "-o", str(target)]
            subprocess.run(cmd, input=PRICES, text=True, check=True)
            result = subprocess.run(cmd, input="CREATE TABLE items (id int PRIMARY KEY)", text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_text(), generate_serializer(PRICES))
