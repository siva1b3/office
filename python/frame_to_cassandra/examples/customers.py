"""Insert customers and, when supplied, their matching orders."""

from cassandra.cluster import Session
from pandas import DataFrame

from ..core.converters import uuid_value
from ..core.exceptions import FieldError
from ..core.writer import WriteReport, insert_dataframe
from ..serializers.customers import CustomerSerializer
from ..serializers.orders import OrderSerializer


def insert_customers(
    session: Session,
    customers_df: DataFrame,
    orders_df: DataFrame | None = None,
    *,
    keyspace: str = "catalog_demo",
) -> tuple[WriteReport, WriteReport]:
    """Always return customer and order reports, even when no orders are supplied."""
    customers = insert_dataframe(session, customers_df, CustomerSerializer, keyspace=keyspace)
    if orders_df is None or orders_df.empty:
        return customers, WriteReport()

    # Include existing customers on retries. Index labels may repeat.
    blocked = {issue.position for issue in customers.failed + customers.rejected}
    confirmed = {
        uuid_value(value)
        for pos, value in enumerate(customers_df.get("customer_id", ()))
        if pos not in blocked
    }

    # Validate in place so rejected orders retain their original DataFrame positions.
    class LinkedOrderSerializer(OrderSerializer):
        @classmethod
        def serialize(cls, row, *, warnings=None):
            values = super().serialize(row, warnings=warnings)
            if values["customer_id"] not in confirmed:
                raise FieldError("customer_id", "customer was not confirmed in this batch")
            return values

    orders = insert_dataframe(session, orders_df, LinkedOrderSerializer, keyspace=keyspace)
    return customers, orders


def main():
    import argparse

    from ..sample_dataframes import _customers, make_customers_and_orders
    from ._demo import run_demo

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers-only", action="store_true", help="Skip the sample orders")
    if parser.parse_args().customers_only:
        run_demo(insert_customers, _customers, "customers")
    else:
        run_demo(insert_customers, make_customers_and_orders, "customers", "orders")


if __name__ == "__main__":
    main()
