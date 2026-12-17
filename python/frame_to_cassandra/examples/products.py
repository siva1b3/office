"""Insert a supplied product DataFrame or run the standalone PoC demo."""

from cassandra.cluster import Session
from pandas import DataFrame

from ..core.writer import WriteReport, insert_dataframe
from ..serializers.products import ProductSerializer


def insert_products(session: Session, df: DataFrame, *, keyspace: str = "catalog_demo") -> WriteReport:
    """Insert products using the caller's session without changing or closing it."""
    return insert_dataframe(session, df, ProductSerializer, keyspace=keyspace)


def main():
    from ..sample_dataframes import make_products
    from ._demo import run_demo

    run_demo(insert_products, make_products, "products")


if __name__ == "__main__":
    main()
