# Schema inspection

`SchemaInspector` queries system metadata using an injected session. It does not read application rows. The default dictionary interface requires only a session implementing `execute()`. Install pandas for the optional DataFrame view.

```python
from schema_inspection import SchemaInspector

def primary_keys(session):
    schema = SchemaInspector(session, timeout=5).inspect("test_01", "table_c")
    return [name for name, column in schema.items() if column["is_primary_key"]]
```

For the supplied schema the result is `["device_id", "location", "recorded_at"]`. The dictionary keeps partition keys first, then clustering keys, then the other columns.

| File | Responsibility |
|---|---|
| [schema_reader.py](schema_reader.py) | Read system_schema.columns with bound keyspace and table names. |
| [schema_parser.py](schema_parser.py) | Order columns and produce metadata dictionaries. |
| [models.py](models.py) | Represent one column and its key classification. |
| [schema_inspector.py](schema_inspector.py) | Expose inspect and get_schema, measure latency and report failures. |
| [exceptions.py](exceptions.py) | Define SchemaError for missing or invisible metadata. |

Keep the full live schema available to validate child relationships. The insert column list is selected separately during preflight. Extend metadata fields in the reader, model and parser together.
