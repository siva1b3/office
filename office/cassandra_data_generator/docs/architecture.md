# Architecture

The application has one composition root in `main.py`. The public interface of each package is listed in its own `__init__.py`. Shared data travels through arguments and return values. There is no global session, shared core package or application manager.

```mermaid
flowchart TD
  A["main.py"] --> B["Load and validate settings"]
  B --> C["Create loggers and metrics"]
  C --> D["Connect and start health probes"]
  D --> E["Inspect and validate every schema"]
  E --> F["Compile column generators"]
  F --> G{"Preflight only?"}
  G -->|Yes| H["Close client and publish summary"]
  G -->|No| I["Generate and insert parent batches"]
  I --> J["Collect confirmed parent keys"]
  J --> K["Plan and insert child rows"]
  K --> L{"More top-level tables?"}
  L -->|Yes| I
  L -->|No| H
```

## Reading main.py

- `main()` creates the eight packages' public objects. The health monitor closes before its Cassandra session.
- `TablePlanner.prepare_all()` checks all targets before any inserts. Each PreparedTable keeps its complete schema for relationship checks and a separate tuple of insert columns. Only configured and inherited fields enter that tuple.
- `write_tables()` selects each parent and its own child tables by fully qualified name. Only confirmed parent keys are passed to `TableWriter.write_child()`.
- `TableWriter.open_inserter()` passes the selected names to DataInserter. `write_batch()` checks health, dispatches rows and forwards results to the terminal metrics collector.

The packages can be moved independently. Outside a package, import its documented classes only. Pass data, sessions or loggers to objects that need them. The [package guide](modules/README.md) lists the contracts.

## Limits

Rows are streamed in batches. Duplicate detection retains the current table's primary keys in memory. Confirmed parent keys and one plan per active child table also consume memory. Worker count bounds simultaneous requests. Each conditional insert is a separate operation. No transaction covers the whole run.
