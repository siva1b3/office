"""Validate every schema and compile column rules before the first write."""

from .generators.boolean_generator import BooleanGenerator
from .generators.date_generator import DateGenerator
from .generators.decimal_generator import DecimalGenerator
from .generators.float_generator import FloatGenerator
from .generators.geographic_coordinate_generator import GeographicCoordinateGenerator
from .generators.integer_generator import IntegerGenerator
from .generators.text_generator import TextGenerator
from .generators.time_generator import TimeGenerator
from .generators.timestamp_generator import TimestampGenerator
from .generators.uuid_generator import UUIDGenerator


GENERATORS = {
    "int": IntegerGenerator,
    "smallint": IntegerGenerator,
    "bigint": IntegerGenerator,
    "float": FloatGenerator,
    "decimal": DecimalGenerator,
    "boolean": BooleanGenerator,
    "text": TextGenerator,
    "uuid": UUIDGenerator,
    "date": DateGenerator,
    "time": TimeGenerator,
    "timestamp": TimestampGenerator,
}


def build_generator(cql_type, rule, count):
    if rule.get("generator") == "geographic":
        return GeographicCoordinateGenerator(cql_type, rule, count)
    cls = GENERATORS.get(cql_type)
    if cls is None:
        raise ValueError(f"unsupported CQL type {cql_type}")
    return cls(cql_type, rule, count)


class TableConfigValidator:
    def validate(self, schema_df, job):
        expected = set(schema_df["column_name"])
        missing = expected - job.columns.keys()
        unknown = job.columns.keys() - expected
        if missing or unknown:
            raise ValueError(f"{job.qualified_name}: missing {sorted(missing)}, unknown {sorted(unknown)}")
        generators = {}
        keys = []
        capacity = 1
        for row in schema_df.itertuples(index=False):
            name = row.column_name
            rule = job.columns[name]
            try:
                if row.column_kind not in ("regular", "partition_key", "clustering"):
                    raise ValueError(f"unsupported column kind {row.column_kind}")
                if not isinstance(rule, dict):
                    raise ValueError("expected a rule mapping")
                if row.is_primary_key and {"null_percentage", "empty_percentage"} & rule.keys():
                    raise ValueError("omit null_percentage and empty_percentage on primary keys")
                generator = build_generator(row.data_type, rule, job.count)
                generators[name] = generator
                if row.is_primary_key:
                    keys.append(name)
                    # Upper bound only. The row generator detects actual collisions.
                    capacity *= sum(source.capacity or job.count for _, source in generator.pools)
            except (ValueError, OverflowError, TypeError) as exc:
                raise ValueError(f"{job.qualified_name}.{name}: {exc}") from exc
        if not keys:
            raise ValueError(f"{job.qualified_name}: no primary key found")
        if capacity < job.count:
            raise ValueError(f"{job.qualified_name}: at most {capacity} full keys for {job.count} rows")
        return generators, tuple(keys)
