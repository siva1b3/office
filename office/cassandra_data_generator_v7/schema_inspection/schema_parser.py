from .exceptions import SchemaError
from .models import Column


class SchemaParser:
    @staticmethod
    def parse(rows, keyspace, table):
        columns = [
            Column(r.column_name, r.type, r.kind, r.position, r.clustering_order) for r in rows
        ]
        if not columns:
            raise SchemaError(f"Schema not found or not visible: {keyspace}.{table}")
        order = {"partition_key": 0, "clustering": 1, "static": 2, "regular": 3}
        columns.sort(key=lambda col: (order.get(col.kind, 4), col.position, col.name))
        return {
            col.name: {
                "type": col.data_type,
                "kind": col.kind,
                "position": col.position,
                "clustering_order": col.clustering_order,
                "is_primary_key": col.is_key,
            }
            for col in columns
        }
