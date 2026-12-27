# Cassandra synthetic data generator

Generate test records for five top-level tables and six child tables. The supplied YAML targets the existing `test_01` keyspace at `172.31.46.223:9042`. Check this address before connecting. The sample client assumes a trusted test environment without authentication or TLS.

**Running `python main.py` writes data.** Start with `--preflight` to read live schema metadata without inserting rows. The generator never creates, drops or truncates tables. Use your existing 11-table schema. Avoid rerunning any destructive setup commands against a populated keyspace.

## Setup

From the extracted folder containing `main.py`, use Python 3.12 in a virtual environment. On Windows PowerShell run the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --preflight
```

For Linux or a Python container with the environment already active, use the following commands.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py --preflight
```

For an offline installation, replace the installation command with `python -m pip install --no-index --find-links=/wheels -r requirements.txt` using compatible wheels. This ZIP includes pinned requirements. It does not bundle wheels or a database.

The tests run offline with schema fixtures, simulated sessions and the Cassandra driver's type encoders. Preflight requires a running server. It verifies metadata and rules for every selected table before inserts begin. It cannot verify write permissions or predict existing key conflicts.

## Run a small test

1. Copy `config.yaml` to `small.yaml` in the same directory. Keep the connection, logging, health and schema settings. Replace only the `data_insertion` section with the example below.
2. Verify the server and keyspace, then run `python main.py --config small.yaml --preflight`.
3. Run `python main.py --config small.yaml` to attempt three inserts. Look for `run_finished` and open the JSON file named by `summary_path`.
4. Use `python main.py` for the supplied workload when ready. The CLI selects the file in this order — `--config`, `CASSANDRA_CONFIG`, then the project's `config.yaml`.

```yaml
data_insertion:
  batch_size: 3
  concurrency: 2
  write_timeout: 15
  tables:
    - table_name: test_01.table_d
      config_file: table_configs/table_d.yaml
      record_count: 3
```

## Default workload

| Top-level table | Records | Child 01 | Child 02 |
|---|---:|---|---|
| table_a | 100 | Skills | Training |
| table_b | 100 | Samples | Reviews |
| table_c | 100 | Alerts | Diagnostics |
| table_d | 100 | — | — |
| table_e | 100 | — | — |

Each confirmed parent in A, B and C contributes 0–100 rows independently to each child table. If all parents succeed, the expected total is **30,500** rows and the upper bound is **60,500**. These are workload estimates. The summary reports actual outcomes.

- Target names use `keyspace.table`. Paths resolve relative to the main YAML. Only selected tables run. Duplicate targets are rejected.
- Define each generated column once. Inherited key columns come from the parent's `column_mapping`. The validator checks names, CQL types, primary keys and supported generators.
- Column values are independent apart from inherited keys. For example, the generator samples `total_value` independently of `quantity` and `unit_price`.
- `batch_size` controls how many rows the application holds for a write cycle. `concurrency` bounds worker threads. Every row uses its own prepared conditional insert. Full-key duplicate detection and confirmed parent keys consume memory proportional to the active table sizes.
- Each run generates fresh data. After a partial run, inspect outcomes before rerunning. Successful inserts remain in Cassandra.

## Changes for existing users

The entry point delegates to `Application`. The old module-level session, configuration and logging helpers have been replaced with explicitly owned objects. Python integrations using the previous helpers must migrate. Table YAML and dependency pins are unchanged. A completed run with conflicts or unconfirmed writes now returns **2**. Scripts that previously accepted exit 0 for partial runs should handle this case.

| Guide | Contents |
|---|---|
| [Architecture](docs/architecture.md) | Class responsibilities, dependency injection and extension points |
| [Observability](docs/observability.md) | Configuration, run IDs, metrics and report fields |
| [Log events](docs/logging-events.md) | Filters and event meanings |
| [Error handling](docs/error-handling.md) | Exit codes, recovery and rerun decisions |
| [Column rules](docs/data_generation_rules/README.md) | Generator settings and examples |
| [Relationships](docs/data_generation_rules/guides/parent_child_relationships.md) | Parent key mapping and child quotas |
