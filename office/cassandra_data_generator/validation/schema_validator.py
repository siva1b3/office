from .exceptions import ValidationError
from .primary_key_validator import PrimaryKeyValidator
from .relationship_validator import RelationshipValidator


class SchemaValidator:
    def validate(self, schema, rules, parent=None, mapping=None):
        """Require full keys, allow omitted regular columns and reject incorrect rules."""
        RelationshipValidator.validate(parent, schema, mapping)
        inherited = set((mapping or {}).values())
        unknown = rules.keys() - schema.keys()
        if unknown:
            raise ValidationError(f"Unknown columns: {sorted(unknown)}")
        duplicate = rules.keys() & inherited
        if duplicate:
            raise ValidationError(f"Mapped columns cannot have rules: {sorted(duplicate)}")

        for name, col in schema.items():
            # Static columns can be left out, but the generator cannot write them.
            if col["kind"] == "static" and name not in rules and name not in inherited:
                continue
            if col["kind"] not in ("partition_key", "clustering", "regular"):
                raise ValidationError(f"{name}: unsupported column kind {col['kind']}")
            if name in rules and not isinstance(rules[name], dict):
                raise ValidationError(f"{name}: expected a rule mapping")

        keys = PrimaryKeyValidator.keys(schema, rules)
        missing = [key for key in keys if key not in rules and key not in inherited]
        if missing:
            raise ValidationError(f"Missing primary key columns: {missing}")
        return keys

    @staticmethod
    def insert_columns(schema, rules, mapping=None):
        """After validation, keep generated and inherited fields in live schema order."""
        supplied = rules.keys() | set((mapping or {}).values())
        return tuple(name for name in schema if name in supplied)

    def check_capacity(self, capacity, count, keys, mapping=None, maximum=None):
        # The per-parent bound applies only if distinct parents cannot share a child key.
        if mapping and set(mapping.values()) <= set(keys):
            count = min(count, maximum)
        PrimaryKeyValidator.check_capacity(capacity, count)
