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


class GeneratorRegistry:
    """Each registry owns its type map so overrides stay local to a run."""

    def __init__(self, overrides=None):
        self._types = {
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

        if overrides:
            self._types.update(overrides)

    def build(self, cql_type, rule, count):
        if rule.get("generator") == "geographic":
            return GeographicCoordinateGenerator(cql_type, rule, count)
        cls = self._types.get(cql_type)
        if cls is None:
            raise ValueError(f"unsupported CQL type {cql_type}")
        return cls(cql_type, rule, count)
