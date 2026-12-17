from cassandra.cluster import Session
from pandas import DataFrame

from ..core.writer import WriteReport, insert_dataframe
from ..serializers.warehouse_inventory import WarehouseInventorySerializer


def insert_warehouse_inventory(
    session: Session, df: DataFrame, *, keyspace: str = "catalog_demo"
) -> WriteReport:
    return insert_dataframe(session, df, WarehouseInventorySerializer, keyspace=keyspace)


def main():
    from ..sample_dataframes import make_warehouse_inventory
    from ._demo import run_demo

    run_demo(insert_warehouse_inventory, make_warehouse_inventory, "warehouse_inventory")


if __name__ == "__main__":
    main()
