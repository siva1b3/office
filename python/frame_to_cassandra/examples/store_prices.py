from cassandra.cluster import Session
from pandas import DataFrame

from ..core.writer import WriteReport, insert_dataframe
from ..serializers.store_prices import StorePriceSerializer


def insert_store_prices(
    session: Session, df: DataFrame, *, keyspace: str = "catalog_demo"
) -> WriteReport:
    return insert_dataframe(session, df, StorePriceSerializer, keyspace=keyspace)


def main():
    from ..sample_dataframes import make_store_prices
    from ._demo import run_demo

    run_demo(insert_store_prices, make_store_prices, "store_prices")


if __name__ == "__main__":
    main()
