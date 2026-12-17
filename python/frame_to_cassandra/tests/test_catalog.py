import os
import unittest
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID, uuid4

import pandas as pd

from ..core.exceptions import FieldError
from ..examples.customers import insert_customers
from ..examples.store_prices import insert_store_prices
from ..examples.warehouse_inventory import insert_warehouse_inventory
from ..sample_dataframes import make_all, make_customers_and_orders
from ..serializers.customers import CustomerSerializer
from ..serializers.orders import OrderSerializer
from ..serializers.store_prices import StorePriceSerializer
from ..serializers.warehouse_inventory import WarehouseInventorySerializer


class CatalogTests(unittest.TestCase):
    def test_conversions_and_missing_fields(self):
        frames = make_all(5)
        stock = WarehouseInventorySerializer.serialize(frames["warehouse_inventory"].iloc[1])
        self.assertIsInstance(stock["quantity_on_hand"], int)
        self.assertNotIn("quantity_reserved", stock)
        self.assertEqual(stock["updated_at"].tzinfo, UTC)
        price = StorePriceSerializer.serialize(frames["store_prices"].iloc[1])
        self.assertEqual(price["list_price_usd"], Decimal("949.99"))
        self.assertNotIn("sale_price_usd", price)
        self.assertNotIn("sale_starts_at", price)
        customer = CustomerSerializer.serialize(frames["customers"].iloc[1])
        self.assertNotIn("phone", customer)
        self.assertEqual(customer["country_code"], "US")
        order = OrderSerializer.serialize(frames["orders"].iloc[1])
        self.assertEqual(order["customer_id"], customer["customer_id"])
        self.assertEqual(order["product_id"], stock["product_id"])
        self.assertNotIn("shipped_at", order)

    def test_keys_and_invalid_numbers(self):
        frames = make_all(1)
        for serializer in (WarehouseInventorySerializer, StorePriceSerializer):
            data = frames[serializer.table].iloc[0].to_dict()
            for key in serializer.primary_key:
                with self.subTest(key=key), self.assertRaises(FieldError) as error:
                    serializer.serialize({**data, key: pd.NA})
                self.assertEqual(error.exception.column, key)
        for serializer, column, value in (
            (WarehouseInventorySerializer, "quantity_on_hand", 0.5),
            (StorePriceSerializer, "list_price_usd", "invalid"),
            (OrderSerializer, "quantity", 0),
        ):
            row = frames[serializer.table].iloc[0].to_dict()
            with self.subTest(column=column), self.assertRaises(FieldError):
                serializer.serialize({**row, column: value})

    def test_optional_orders_do_not_query_orders_table(self):
        customers, orders = make_customers_and_orders(3)
        for args in ((), (None,), (pd.DataFrame(),), (orders.head(0),)):
            with self.subTest(args=args):
                session = Mock()
                session.execute_concurrent_with_args.return_value = [
                    (True, SimpleNamespace(was_applied=True))
                ] * len(customers)
                parents, children = insert_customers(session, customers, *args)
                self.assertEqual(parents.inserted, 3)
                self.assertEqual(children.inserted, 0)
                self.assertFalse(children.failed or children.rejected or children.existing)
                session.prepare.assert_called_once()
                self.assertIn('"catalog_demo"."customers"', session.prepare.call_args.args[0])
                session.execute_concurrent_with_args.assert_called_once()

    def test_partial_failure_keeps_original_positions(self):
        customers, orders = make_customers_and_orders(5)
        customers.loc[1, "full_name"] = " "
        orders.loc[3, "customer_id"] = str(uuid4())  # No matching customer.
        customers.index = orders.index = [7] * 5
        inserted = (True, SimpleNamespace(was_applied=True))
        existing = (True, SimpleNamespace(was_applied=False))
        session = Mock()
        session.execute_concurrent_with_args.side_effect = [
            [existing, (False, TimeoutError()), inserted, inserted],
            [inserted, inserted],
        ]
        parents, children = insert_customers(session, customers, orders, keyspace="office")
        self.assertEqual([e.position for e in parents.rejected], [1])
        self.assertEqual([e.position for e in parents.failed], [2])
        self.assertEqual([e.position for e in children.rejected], [1, 2, 3])
        self.assertEqual(children.inserted, 2)
        self.assertEqual([call.args[0].split()[2] for call in session.prepare.call_args_list],
                         ['"office"."customers"', '"office"."orders"'])
        sent = session.execute_concurrent_with_args.call_args.args[1]
        self.assertEqual([r[0] for r in sent], [UUID(orders.iloc[i].order_id) for i in (0, 4)])

    def test_no_confirmed_customers(self):
        customers, orders = make_customers_and_orders(3)
        session = Mock()
        _, children = insert_customers(session, customers.drop(columns="customer_id"), orders)
        self.assertEqual(len(children.rejected), 3)
        session.prepare.assert_not_called()


@unittest.skipUnless(os.getenv("RUN_CASSANDRA_TESTS") == "1", "opt-in live Cassandra test")
class LiveCatalogTest(unittest.TestCase):
    def test_four_tables(self):
        from ..config.database import open_session

        frames = make_all()
        # Use unique text keys in both composite-key tables, even on a shared PoC.
        prefix = uuid4().hex
        frames["warehouse_inventory"]["aisle_code"] = prefix + frames["warehouse_inventory"]["aisle_code"]
        frames["store_prices"]["sku"] = prefix + frames["store_prices"]["sku"]
        stock, prices = frames["warehouse_inventory"], frames["store_prices"]
        customers, orders = frames["customers"], frames["orders"]

        def write(session):
            return (
                insert_warehouse_inventory(session, stock),
                insert_store_prices(session, prices),
                *insert_customers(session, customers, orders),
            )

        with open_session() as session:
            checks = []
            for serializer in (OrderSerializer, CustomerSerializer,
                               StorePriceSerializer, WarehouseInventorySerializer):
                where = " AND ".join(f"{col} = ?" for col in serializer.primary_key)
                target = f"catalog_demo.{serializer.table} WHERE {where}"
                read = session.prepare(f"SELECT * FROM {target}")
                delete = session.prepare(f"DELETE FROM {target}")
                for source in frames[serializer.table].to_dict("records"):
                    row = serializer.serialize(source)
                    key = tuple(row[col] for col in serializer.primary_key)
                    self.assertIsNone(session.execute(read, key).one())
                    checks.append((read, delete, key, row))
            try:
                for report in write(session):
                    self.assertEqual(report.inserted, 100, report)
                for report in write(session):
                    self.assertEqual(report.existing, 100, report)
                for read, _, key, expected in checks:
                    stored = session.execute(read, key).one()._asdict()
                    for name, value in stored.items():
                        if name == "updated_at":
                            self.assertIsInstance(value, datetime)
                            continue
                        wanted = expected.get(name)
                        if isinstance(wanted, datetime):
                            wanted = wanted.replace(tzinfo=None)
                        self.assertEqual(value, wanted, (key, name))
                self.assertIsNone(session.keyspace)
            finally:
                for _, delete, key, _ in checks:
                    session.execute(delete, key)
