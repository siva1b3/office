from time import monotonic

from .exceptions import SchemaError
from .schema_parser import SchemaParser
from .schema_reader import SchemaReader


class SchemaInspector:
    def __init__(self, session, timeout=5, logger=None):
        self.reader = SchemaReader(session, timeout)
        self.log = logger

    def inspect(self, keyspace, table):
        """Return ordered metadata as a plain mapping so consumers need no model imports."""
        start = monotonic()
        try:
            columns = SchemaParser.parse(self.reader.read(keyspace, table), keyspace, table)
        except Exception as exc:
            if self.log:
                self.log.error(
                    "schema_inspection_failed",
                    keyspace=keyspace,
                    table=table,
                    error_type=type(exc).__name__,
                    reason=str(exc) if isinstance(exc, SchemaError) else None,
                )
            raise
        if self.log:
            self.log.info(
                "schema_inspected",
                keyspace=keyspace,
                table=table,
                column_count=len(columns),
                latency_ms=round((monotonic() - start) * 1000, 2),
            )
        return columns

    def get_schema(self, keyspace, table):
        """Optional DataFrame view for callers that use pandas."""
        import pandas as pd

        return pd.DataFrame(
            [
                dict(
                    keyspace=keyspace,
                    table=table,
                    column_name=name,
                    data_type=col["type"],
                    column_kind=col["kind"],
                    position=col["position"],
                    clustering_order=col["clustering_order"],
                    is_primary_key=col["is_primary_key"],
                )
                for name, col in self.inspect(keyspace, table).items()
            ]
        )
