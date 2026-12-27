# Validation

`ConfigValidator` checks application settings. `SchemaValidator` compares a plain metadata dictionary with column rules and an optional parent mapping. This package uses the Python standard library.

```python
from validation import SchemaValidator

schema = {
    "id": {"kind": "partition_key", "type": "uuid"},
    "experience": {"kind": "regular", "type": "smallint"},
}
rules = {"id": {"generator": "uuid"}}
validator = SchemaValidator()
assert validator.validate(schema, rules) == ("id",)
assert validator.insert_columns(schema, rules) == ("id",)
```

## Validation order

1. [config_validator.py](config_validator.py) checks connection settings, timeouts, logging and write limits.
2. [relationship_validator.py](relationship_validator.py) requires a complete, type-compatible mapping from parent keys to distinct child columns.
3. [schema_validator.py](schema_validator.py) rejects unknown fields and attempts to generate mapped fields. Missing non-key columns are allowed.
4. [primary_key_validator.py](primary_key_validator.py) identifies partition and clustering keys and checks key restrictions and capacity. Every key must be configured or inherited.
5. After validation, `insert_columns()` returns generated and mapped names in schema order. This prevents missing fields from reaching parameter binding.

[exceptions.py](exceptions.py) defines ValidationError, a ValueError subclass. Generator-specific ranges and syntax are checked when the generator is built. To modify the optional-column policy, start in schema_validator.py and run the [validation tests](../tests/test_validation.py).
