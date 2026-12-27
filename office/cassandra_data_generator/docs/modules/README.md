# Public interfaces

Copy the complete package directory, including its initializer and subfolders, into a Python 3.12 project. Each package can be imported directly from its parent directory. The project requirements pin all dependencies for the full application.

| Package | Public classes | External dependencies and inputs |
|---|---|---|
| [configuration](../../configuration/README.md) | ConfigManager | PyYAML. Pass the main YAML path. Access data and call load_jobs() for table files. |
| [observability](../../observability/README.md) | LoggingManager, MetricsCollector | structlog and rich. Pass logging options. Use get_logger(component) to create a bound logger. |
| [cassandra_client](../../cassandra_client/README.md) | CassandraClient, HealthMonitor | cassandra-driver. Enter the client context to get a session. Give that session and probe settings to HealthMonitor. |
| [schema_inspection](../../schema_inspection/README.md) | SchemaInspector | Pass a session with execute(). inspect() returns a dictionary. The optional get_schema() DataFrame view requires pandas. |
| [validation](../../validation/README.md) | ConfigValidator, SchemaValidator | Standard library. Pass plain settings or schema and rule dictionaries. |
| [data_generation](../../data_generation/README.md) | DataGenerator | Standard library. Pass CQL type names, rules, primary key names and row count. |
| [data_insertion](../../data_insertion/README.md) | DataInserter | Pass a session with prepare() and execute(). Results must expose was_applied. |
| [relationship_management](../../relationship_management/README.md) | RelationshipManager | Standard library. Pass rows and confirmed indices to confirmed_keys(). Pass those keys, a mapping and bounds to plan(). |

## Generate rows without Cassandra

```python
from data_generation import DataGenerator

generator = DataGenerator(
    types={"id": "int", "department": "text"},
    rules={
        "id": {"generator": "sequence"},
        "department": {"generator": "choice", "values": ["QA", "Engineering"]},
    },
    keys=("id",),
    count=5,
)
for batch in generator.generate_batches(batch_size=2):
    print(batch)
```

## Map confirmed parents without a session

```python
from relationship_management import RelationshipManager

manager = RelationshipManager()
parents = manager.confirmed_keys([{"id": 10}, {"id": 11}], [1], ["id"])
plan = manager.plan(parents, {"id": "employee_id"}, 2, 2)
assert plan.groups == [({"employee_id": 11}, 2)]
```

A schema mapping uses column names as keys. Each value contains type, kind, position, clustering_order and is_primary_key. Only type and kind are required by SchemaValidator. After validation, insert_columns() selects configured and inherited fields. A logger, when supplied, should accept structured keyword fields. No other application package is required to construct a database client.
