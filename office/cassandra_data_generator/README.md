# Cassandra data generator V7

Start with [main.py](main.py). It imports 11 public classes from eight independent packages and wires them together. No package imports a sibling package. You can copy an individual package into another Python project and install its dependencies from the [module guide](docs/modules/README.md).

## Optional columns

To skip `experience`, remove its entire rule from [table_a.yaml](table_configs/table_a.yaml). V7 warns once per affected table and omits unconfigured non-key columns from the prepared INSERT. All partition and clustering key fields must still be generated or inherited. Unknown names and invalid rules fail validation.

The bundled table files retain the original rules. If you keep customized YAML from an earlier version, copy those settings into this new folder and run preflight before writing. See the [table guide](table_configs/README.md) for an example with only a few columns.

## First run

Use Python 3.12 from this directory. The bundled configuration points to the existing `test_01` keyspace on `172.31.46.223:9042`. Check the address before connecting. The sample client uses an unauthenticated connection without TLS on a trusted test network.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py --preflight
```

The tests run offline. Preflight reads live metadata and validates every selected table without inserting records. The application assumes that the schema exists. It does not create, truncate or drop tables.

**The next command writes data.** Use a disposable test keyspace. For a small run, see the [three-row example](docs/configuration.md).

```bash
python main.py
```

The default workload includes 500 top-level rows. Each confirmed parent in tables A, B and C can have 0–100 rows in each of two child tables. The upper bound is 60,500 rows. Every insert uses `IF NOT EXISTS`. Rerunning can add new data.

## Results

Each batch prints one line in the terminal. The final table shows requested rows, confirmed inserts, conflicts, unconfirmed outcomes and elapsed time by table. Nothing is written to a log or report file. An exit code of 0 means success, 1 means failure, 2 means partial completion during a valid run and 130 means interruption. Check the [recovery guide](docs/error_handling.md) before rerunning after a failure.

## Guides

Every folder includes a README. See the [documentation index](docs/README.md) or start with the [tests](tests/README.md).

- [Installation](docs/installation.md)
- [Architecture](docs/architecture.md)
- [Package interfaces and dependencies](docs/modules/README.md)
- [Configuration](docs/configuration.md)
- [Column rules](docs/data_generation_rules/README.md)
- [Observability](docs/observability.md) and [event names](docs/logging_events.md)
- [Testing](docs/testing.md)
