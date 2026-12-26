from uuid import UUID, uuid4

from . import ColumnGenerator, Source, constant, fields


class UUIDGenerator(ColumnGenerator):
    default = "uuid"

    def literal(self, method, args, size):
        if method == "uuid":
            fields(args)
            return Source(lambda rng: uuid4(), True, None)
        if method == "fixed":
            fields(args, ["fixed_value"])
            value = args["fixed_value"]
            if not isinstance(value, str) or str(UUID(value)) != value.lower():
                raise ValueError("expected a canonical UUID string")
            return constant(UUID(value))
        raise ValueError("expected uuid or fixed")
