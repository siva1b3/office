from .exceptions import ValidationError


class PrimaryKeyValidator:
    @staticmethod
    def keys(schema, rules):
        keys = tuple(
            name for name, col in schema.items() if col["kind"] in ("partition_key", "clustering")
        )
        if not any(col["kind"] == "partition_key" for col in schema.values()):
            raise ValidationError("No partition key")
        for key in keys:
            if key in rules and {"null_percentage", "empty_percentage"} & rules[key].keys():
                raise ValidationError(
                    f"{key}: omit null_percentage and empty_percentage on primary keys"
                )
        return keys

    @staticmethod
    def check_capacity(capacity, required):
        if capacity < required:
            raise ValidationError(f"At most {capacity} full keys for {required} rows")
