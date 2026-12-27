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

- `main()` selects configuration, creates services and manages the connection and health monitor. The monitor exits before its session closes. A bound `write_table` call reuses the same dependencies for every target.
- `preflight()` reads ordered metadata, checks relationships and validates generator rules before the first prepared insert. It keeps the schema and generator for each fully qualified table.
- `write_table()` connects generation, health checks, insertion and reporting. Parent keys are extracted from confirmed input indices. Each child group inherits the full composite key where applicable. Child quotas use the actual planned count.

The packages can be moved independently. Outside a package, import its documented classes only. Pass data, sessions or loggers to objects that need them. The [package guide](modules/README.md) lists the contracts.

## Limits

Rows are streamed in batches. Duplicate detection retains the current table's primary keys in memory. Confirmed parent keys and one plan per active child table also consume memory. Worker count bounds simultaneous requests. Each conditional insert is a separate operation. No transaction covers the whole run.
