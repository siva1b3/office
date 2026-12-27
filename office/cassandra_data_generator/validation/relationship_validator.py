from .exceptions import ValidationError


class RelationshipValidator:
    @staticmethod
    def validate(parent, schema, mapping):
        if parent is None:
            if mapping:
                raise ValidationError("Parent schema required for mapped columns")
            return
        keys = {
            name for name, col in parent.items() if col["kind"] in ("partition_key", "clustering")
        }
        if not mapping or mapping.keys() != keys or len(set(mapping.values())) != len(mapping):
            raise ValidationError(
                f"Map the complete parent primary key {sorted(keys)} exactly once"
            )
        for source, target in mapping.items():
            if target not in schema or parent[source]["type"] != schema[target]["type"]:
                raise ValidationError(
                    f"Invalid mapping {source} to {target}: check column type or name"
                )
