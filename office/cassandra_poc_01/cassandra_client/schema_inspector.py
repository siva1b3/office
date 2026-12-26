import time

import pandas as pd

from cassandra_client import get_logger, load_config


class CassandraSchemaInspector:
    """Read live column metadata without accessing application rows."""

    QUERY = """
        SELECT keyspace_name, table_name, column_name,
               type, kind, position, clustering_order
        FROM system_schema.columns
        WHERE keyspace_name = %s AND table_name = %s
    """

    def __init__(self, session, config, logger):
        self.session = session
        self.timeout = config["timeout"]
        self.log = logger

        if self.timeout <= 0:
            raise ValueError("Schema query timeout must be positive")

    def get_schema(self, keyspace, table):
        if not keyspace or not table:
            raise ValueError("Keyspace and table must be specified")

        started = time.monotonic()
        try:
            rows = self.session.execute(
                self.QUERY, (keyspace, table), timeout=self.timeout
            )

            records = [
                {
                    "keyspace": row.keyspace_name,
                    "table": row.table_name,
                    "column_name": row.column_name,
                    "data_type": row.type,
                    "column_kind": row.kind,
                    "position": row.position,
                    "clustering_order": row.clustering_order,
                    "is_primary_key": row.kind in ("partition_key", "clustering"),
                }
                for row in rows
            ]

            if not records:
                raise ValueError(f"Schema not found or not visible: {keyspace}.{table}")

            order = {
                "partition_key": 0,
                "clustering": 1,
                "static": 2,
                "regular": 3,
            }

            df = pd.DataFrame(records)
            df = (
                df.assign(_order=df["column_kind"].map(order))
                .sort_values(["_order", "position", "column_name"])
                .drop(columns="_order")
                .reset_index(drop=True)
            )

        except Exception:
            self.log.exception("schema_inspection_failed", keyspace=keyspace, table=table)
            raise

        self.log.info(
            "schema_inspected",
            keyspace=keyspace,
            table=table,
            column_count=len(df),
            latency_ms=round((time.monotonic() - started) * 1000, 2),
        )
        return df


def get_schema(session, keyspace, table):
    """Public service interface for inspecting any table."""
    inspector = CassandraSchemaInspector(
        session, load_config()["schema"], get_logger("cassandra.schema")
    )
    return inspector.get_schema(keyspace, table)
