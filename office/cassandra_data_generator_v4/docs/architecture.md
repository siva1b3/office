# Architecture

The process owns a single Cassandra client for a run. The client owns a lifecycle manager and a health monitor. Each connection, logger, generator, plan and counter has an explicit owner. Importing the application starts no services.

```mermaid
flowchart TD
    CLI["main.py"] --> App["Application"]
    App --> Config["ConfigManager and TableConfigLoader"]
    App --> Client["CassandraClient"]
    App --> Manager["GenerationManager"]
    App --> Logs["LoggingManager and RunSummary"]
    Client --> Life["CassandraLifecycleManager"]
    Client --> Monitor["CassandraHealthMonitor"]
    Client --> Schema["CassandraSchemaInspector"]
    Manager --> Plan["GenerationPlanner"]
    Plan --> Validate["TableConfigValidator"]
    Validate --> Registry["GeneratorRegistry"]
    Manager --> Rel["RelationshipManager"]
    Manager --> Exec["TableExecutor"]
    Exec --> Gen["DataGenerator"]
    Exec --> Write["CassandraDataInserter"]
    Exec --> Metrics["MetricsCollector"]
    Logs --> Metrics
```

## Consumer interface

A Python caller can perform the same read-only checks as the CLI. The return value is the command exit code.

```python
from data_generation.generation_manager import Application

app = Application()
exit_code = app.main(["--config", "config.yaml", "--preflight"])
```

To inspect metadata from an existing project without starting generation, create the client explicitly.

```python
from core.config import ConfigManager
from observability.logging_manager import LoggingManager
from cassandra_client.client import CassandraClient

config = ConfigManager()
with LoggingManager(config.data["logging"]) as logs:
    with CassandraClient(config.data, logs) as client:
        schema = client.get_schema("test_01", "table_c")
        print(schema[["column_name", "column_kind", "data_type"]])
```

## Execution order

1. Application loads YAML, builds the run context and configures a scoped logger. TableConfigLoader reads table files and builds TableJob instances before opening the database connection.
2. CassandraClient opens one session and starts the monitoring thread after an initial synchronous probe. A failed initial probe closes the client.
3. GenerationPlanner asks the client for column metadata. TableConfigValidator checks every table and compiles generators from the registry. A preflight-only command stops after this step.
4. TableExecutor creates a DataGenerator and a per-table CassandraDataInserter. The generator draws from remaining column quotas. It checks at most 100 key candidates for a row. If the key space is nearly full, generation can fail despite passing the theoretical capacity check.
5. The inserter uses a bounded thread pool and returns a BatchResult. The coordinator records counts and keeps only confirmed parent keys for child generation. Workers do not update shared counters.
6. RelationshipManager chooses child counts and maps complete primary keys. GenerationPlanner recalculates quotas for the actual child total. TableExecutor handles both parent and child writes. Each table finishes before the next starts.
7. The client stops the monitor, closes the cluster, and returns control to Application. RunSummary publishes the results.

## Extension points

- Inject a client factory into Application for offline execution. It must return a context manager with a session, get_schema and is_healthy.
- Supply a custom registry to TableConfigValidator, for example `TableConfigValidator(GeneratorRegistry({"int": MyIntegerGenerator}))`. The override belongs to that registry instance.
- Add type-specific behaviour in a generator subclass. Shared validation, quota rounding and value sources live in `generators/utils.py`. Common column behaviour lives in `generators/base.py`.
- Pass a writer factory to TableExecutor for tests or alternate write implementations. Preserve the original input order in BatchResult.inserted_indices.
- A plan contains stateful column generators. Build a fresh plan and collector for each run.
