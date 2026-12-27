from .exceptions import ValidationError
from .primary_key_validator import PrimaryKeyValidator
from .relationship_validator import RelationshipValidator


class SchemaValidator:
    def validate(self, schema, rules, parent=None, mapping=None):
        """Check schema coverage and inheritance. Return primary keys in schema order."""
        RelationshipValidator.validate(parent, schema, mapping)
        inherited = set((mapping or {}).values())
        expected = schema.keys() - inherited
        if expected != rules.keys():
            raise ValidationError(
                f"Missing {sorted(expected - rules.keys())}, unexpected {sorted(rules.keys() - expected)}"
            )
        for name, col in schema.items():
            if col["kind"] not in ("partition_key", "clustering", "regular"):
                raise ValidationError(f"{name}: unsupported column kind {col['kind']}")
            if name in rules and not isinstance(rules[name], dict):
                raise ValidationError(f"{name}: expected a rule mapping")
        return PrimaryKeyValidator.keys(schema, rules)

    def check_capacity(self, capacity, count, keys, mapping=None, maximum=None):
        # The per-parent bound applies only if distinct parents cannot share a child key.
        if mapping and set(mapping.values()) <= set(keys):
            count = min(count, maximum)
        PrimaryKeyValidator.check_capacity(capacity, count)
