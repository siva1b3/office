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
    @staticmethod
    def validate_mapping(parent_schema, child_schema, job):
        mapping = job.relationship.mapping
        parent_types = {r.column_name: r.data_type for r in parent_schema.itertuples()
                        if r.is_primary_key}
        child_types = dict(zip(child_schema["column_name"], child_schema["data_type"]))
        if mapping.keys() != parent_types.keys():
            raise ValueError(f"{job.qualified_name}: map the complete parent primary key "
                             f"{sorted(parent_types)} exactly once")
        for source, target in mapping.items():
            if target in job.columns:
                raise ValueError(f"{job.qualified_name}.{target}: mapped columns cannot have rules")
            if child_types.get(target) != parent_types[source]:
                raise ValueError(f"{job.qualified_name}.{target}: mapping from {source} "
                                 f"requires a {parent_types[source]} column")

    def validate(self, schema_df, job, parent_schema=None):
        inherited = set()
        if job.relationship:
            self.validate_mapping(parent_schema, schema_df, job)
            inherited.update(job.relationship.mapping.values())
        expected = set(schema_df["column_name"]) - inherited
        missing = expected - job.columns.keys()
        unknown = job.columns.keys() - expected
        if missing or unknown:
            raise ValueError(f"{job.qualified_name}: missing {sorted(missing)}, unknown {sorted(unknown)}")
        generators = {}
        keys = []
        capacity = 1
        size = max(1, job.count)  # Validate the rules even for a disabled (0..0) child.
        for row in schema_df.itertuples(index=False):
            name = row.column_name
            try:
                if row.column_kind not in ("regular", "partition_key", "clustering"):
                    raise ValueError(f"unsupported column kind {row.column_kind}")
                if row.is_primary_key:
                    keys.append(name)
                if name in inherited:
                    continue
                rule = job.columns[name]
                if not isinstance(rule, dict):
                    raise ValueError("expected a rule mapping")
                if row.is_primary_key and {"null_percentage", "empty_percentage"} & rule.keys():
                    raise ValueError("omit null_percentage and empty_percentage on primary keys")
                generator = build_generator(row.data_type, rule, size)
                generators[name] = generator
                if row.is_primary_key:
                    capacity *= sum(source.capacity or size for _, source in generator.pools)
            except (ValueError, OverflowError, TypeError) as exc:
                raise ValueError(f"{job.qualified_name}.{name}: {exc}") from exc
        if not keys:
            raise ValueError(f"{job.qualified_name}: no primary key found")
        # Siblings share the mapped key. Their remaining key fields distinguish them.
        required = job.count
        if inherited.intersection(keys):
            required = min(job.count, job.relationship.maximum)
        if capacity < required:
            raise ValueError(f"{job.qualified_name}: at most {capacity} full keys for {required} rows")
        return generators, tuple(keys)
