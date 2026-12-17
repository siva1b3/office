import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID, uuid4

import pandas as pd
from cassandra.query import UNSET_VALUE

from ..config.database import open_session
from ..core.fields import Field
from ..core.serializer import Serializer
from ..core.writer import insert_dataframe
from ..sample_dataframes import make_products
from ..serializers.products import ProductSerializer


class WriterTests(unittest.TestCase):
    def test_keyspace_per_call(self):
        session = Mock(keyspace=None)
        session.execute_concurrent_with_args.return_value = [(True, SimpleNamespace(was_applied=True))]
        frame = make_products(1)
        for target in ("catalog_demo", "other_catalog"):
            insert_dataframe(session, frame, ProductSerializer, keyspace=target)
            self.assertIn(f'INSERT INTO "{target}"."products"', session.prepare.call_args.args[0])
        session.set_keyspace.assert_not_called()

    def test_missing_or_invalid_keyspace(self):
        session = Mock(keyspace=None)
        for target in (None, "", "bad.name"):
            with self.assertRaises(ValueError):
                insert_dataframe(session, make_products(1), ProductSerializer, keyspace=target)
        session.prepare.assert_not_called()

    def test_mixed_outcomes_and_repeated_index(self):
        frame = make_products(5)
        frame.index = [42] * 5
        frame["average_rating"] = ["bad", "3", "4", "5", "2"]
        frame["price_usd"] = ["7", "bad", "5", "3", "2"]
        frame.iloc[4, frame.columns.get_loc("product_id")] = frame.iloc[0].product_id
        session = Mock(keyspace="catalog_demo")
        session.execute_concurrent_with_args.side_effect = [
            [(True, SimpleNamespace(was_applied=True))],
            [(True, SimpleNamespace(was_applied=False)), (False, TimeoutError("offline"))],
        ]
        report = insert_dataframe(session, frame, ProductSerializer, chunk_size=2)
        self.assertEqual((report.inserted, report.existing), (1, 1))
        self.assertEqual([e.position for e in report.rejected], [1, 4])
        self.assertEqual(report.rejected[0].column, "price_usd")
        self.assertEqual(report.failed[0].position, 3)
        self.assertEqual(report.failed[0].index, 42)
        self.assertEqual(report.skipped_fields[0].column, "average_rating")
        session.prepare.assert_called_once()
        query = session.prepare.call_args.args[0]
        self.assertIn("IF NOT EXISTS", query)
        self.assertEqual(query.count("?"), len(ProductSerializer.fields))
        first_row = session.execute_concurrent_with_args.call_args_list[0].args[1][0]
        bound = dict(zip(ProductSerializer.fields, first_row, strict=True))
        self.assertIs(bound["average_rating"], UNSET_VALUE)
        self.assertEqual(bound["model_name"], frame.iloc[0]["name"])

    def test_no_queries_for_empty_or_invalid_input(self):
        session = Mock(keyspace="catalog_demo")
        insert_dataframe(session, pd.DataFrame(), ProductSerializer)
        report = insert_dataframe(session, make_products(2).drop(columns="product_id"), ProductSerializer)
        self.assertEqual(len(report.rejected), 2)
        self.assertEqual(session.mock_calls, [])

    def test_composite_key(self):
        class Demo(Serializer):
            table = "demo"
            primary_key = ("a", "b")
            fields = {"a": Field(int), "b": Field(str)}

        frame = pd.DataFrame({"a": [1, 1, 1], "b": ["x", "y", None]})
        session = Mock(keyspace="catalog_demo")
        session.execute_concurrent_with_args.return_value = [(True, SimpleNamespace(was_applied=True))] * 2
        report = insert_dataframe(session, frame, Demo)
        self.assertEqual(report.inserted, 2)
        self.assertEqual(report.rejected[0].column, "b")


@unittest.skipUnless(os.getenv("RUN_CASSANDRA_TESTS") == "1", "opt-in live Cassandra test")
class LiveProductsTest(unittest.TestCase):
    def test_round_trip(self):
        frame = make_products()
        # Fresh keys isolate this test from any prior run of the example.
        ids = [uuid4() for _ in range(len(frame))]
        frame["product_id"] = [str(key) for key in ids]
        with open_session() as session:
            self.assertIsNone(session.keyspace)
            read = session.prepare('SELECT * FROM catalog_demo.products WHERE product_id = ?')
            delete = session.prepare(
                'DELETE FROM catalog_demo.products WHERE product_id = ? IF revision_id = ?'
            )
            for key in ids:
                self.assertIsNone(session.execute(read, [key]).one())
            try:
                result = insert_dataframe(
                    session, frame, ProductSerializer, keyspace="catalog_demo", chunk_size=37
                )
                self.assertEqual(result.inserted, len(frame), result)
                self.assertFalse(result.skipped_fields)
                changed = frame.assign(name="must not overwrite")
                replay = insert_dataframe(session, changed, ProductSerializer, keyspace="catalog_demo")
                self.assertIsNone(session.keyspace)
                self.assertEqual(replay.existing, len(frame), replay)
                revisions = set()
                for row in frame.to_dict("records"):
                    key = UUID(row["product_id"])
                    stored = session.execute(read, [key]).one()._asdict()
                    expected = ProductSerializer.serialize(row)
                    self.assertEqual(stored.keys(), ProductSerializer.fields.keys())
                    self.assertEqual(stored["revision_id"].version, 1)
                    revisions.add(stored["revision_id"])
                    self.assertIsNotNone(stored["updated_at"])
                    for name, actual in stored.items():
                        if name in ("updated_at", "revision_id"):
                            continue
                        value = expected.get(name)
                        with self.subTest(product=key, column=name):
                            if isinstance(value, float):
                                self.assertAlmostEqual(actual, value, places=5)
                            elif isinstance(value, set):
                                self.assertEqual(set(actual), value)
                            elif isinstance(value, dict):
                                self.assertEqual(dict(actual), value)
                            else:
                                self.assertEqual(actual, value)
                self.assertEqual(len(revisions), len(frame))
            finally:
                for key in ids:
                    row = session.execute(read, [key]).one()
                    if row is not None:
                        session.execute(delete, [key, row.revision_id])
                for key in ids:
                    self.assertIsNone(session.execute(read, [key]).one())
