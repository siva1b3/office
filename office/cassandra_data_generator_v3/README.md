# Cassandra synthetic data loader v3

The same Python generator and inserter handle all 11 tables. The relationship manager supplies mapped values and child counts for each confirmed parent. It never opens a Cassandra session or generates child records.

**Running `python main.py` writes data to the configured server.** The supplied configuration targets `172.31.46.223:9042` and requests 1,000 rows per top-level table. With successful parent writes the expected total is 305,000 rows. The maximum is 605,000. Try the [9–18 row example](docs/data_generation_rules/guides/parent_child_relationships.md) before the full workload.

| Top-level table | First child | Second child |
|---|---|---|
| table_a | table_a_child_01 · skills | table_a_child_02 · training |
| table_b | table_b_child_01 · samples | table_b_child_02 · reviews |
| table_c | table_c_child_01 · alerts | table_c_child_02 · diagnostics |
| table_d | Independent latitude and longitude strings | — |
| table_e | Independent source and destination coordinate pairs | — |

## Upgrade from v2

Extract into a fresh folder and retain a copy of any customized configuration. The v2 main configuration still works without children. To enable the examples, use the v3 configuration or merge its six nested child entries. Keep the fully qualified names and the existing V2 schemas for A, B and C.

From the project root on a machine with cqlsh access to the existing test keyspace, create the six child tables.

```bash
cqlsh 172.31.46.223 9042 -f schemas/parent_child_tables.cql
```

If the v2 geographic tables D and E do not exist, create them too.

```bash
cqlsh 172.31.46.223 9042 -f schemas/geographic_tables.cql
```

Both scripts use `CREATE TABLE IF NOT EXISTS`. Neither script deletes data or creates the keyspace or the original A–C tables. Adjust the keyspace in the scripts and configuration together if needed. All selected tables must exist before the first insert.

See the [relationship guide](docs/data_generation_rules/guides/parent_child_relationships.md) for mappings, per-parent ranges and verification queries. See [geographic settings](docs/data_generation_rules/guides/geographic_coordinates.md) for coordinate formats.

## Quick start

1. Unzip the project into a clean folder mounted at `/app`. Preserve your existing Compose file, credentials and database volume. The package assumes Python 3.11+ with compatible builds of the supplied packages. Use the existing Python container with its installed libraries.
2. Check `config.yaml`. The contact point is the private IP `172.31.46.223` on port 9042. Verify that the container can reach it. The sample client uses an unauthenticated connection with no TLS on a trusted test network. It ignores CASSANDRA_HOST and CASSANDRA_PORT. CASSANDRA_CONFIG optionally selects another main YAML file.
3. In the container, verify the dependencies and run the offline tests.

```bash
cd /app
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The dependency pins are unchanged from v1. For an offline environment use your matching wheel directory.

```bash
python -m pip install --no-index --find-links=/wheels -r requirements.txt
```

4. To check the configured tables and rules against a live test schema without writing records, run this optional preflight from /app.

```bash
python - <<'PY'
from cassandra_client import get_logger, load_config
from cassandra_client.lifecycle_manager import get_session
from data_generation.generation_manager import GenerationManager

manager = GenerationManager(get_session(), load_config(), get_logger("preflight"))
_, plans = manager.preflight()
for root, children in plans:
    for plan in [root, *children]:
        print(plan.job.qualified_name, "max rows", plan.job.count, "keys", plan.keys)
PY
```

5. Run the loader when the targets and counts are correct.

```bash
python main.py
```

## Select the tables in one place

Edit only the `data_insertion` section of the main YAML to choose the targets, their rule files, and record counts. Keep the connection, health, schema and logging sections.

```yaml
data_insertion:
  batch_size: 100
  concurrency: 8
  write_timeout: 15
  tables:
    - table_name: test_01.table_a
      config_file: table_configs/table_a.yaml
      record_count: 1000
```

- Each target must have exactly two parts separated by a dot. Use letters, digits and underscores with the exact case stored in Cassandra metadata. Omit CQL identifier quotes. YAML quotes around the whole string are fine.
- You may add `test_02.table_a` alongside `test_01.table_a`. Repeating the same fully qualified target is an error. Each job carries its own keyspace through schema inspection, logs and prepared writes. The session never switches keyspaces.
- Remove an entry to skip it. Order controls processing order. Use a positive integer for each count, batch size, worker count and write timeout in seconds.
- File paths are relative to the main YAML. Configuration is read on startup. Restart the command after modifying YAML.
- Each table file supplies one rule per independently generated column under `columns`. Mapped columns are omitted. Types and primary keys come from live metadata. Missing, duplicate and unknown column names, static columns, unsupported types and incompatible settings cause preflight to fail.
- Use the [category guides and examples](docs/data_generation_rules/README.md). The bundled table files demonstrate all 11 supported CQL types. Aside from inherited keys, generated columns are independent. For example, total_value is sampled independently of quantity and unit_price. Timestamps and times are independent as well.

## What happens during a run

| Module | Responsibility |
|---|---|
| main.py | Obtain the session, consult the health boolean and call run_generation |
| cassandra_client/__init__.py | Safe YAML parsing with duplicate-key checks and cached configuration |
| cassandra_client/lifecycle_manager.py | One keyspace-independent session per process, connection retries and normal shutdown |
| cassandra_client/health_monitor.py | Initial probe and periodic health checks on the shared session |
| cassandra_client/schema_inspector.py | Inspect system_schema.columns as a DataFrame |
| data_generation/config_loader.py | Resolve jobs and read individual table files |
| data_generation/config_validator.py | Compare names and types, validate keys and compile generators |
| data_generation/generators/ | Ten generators with shared quota, sequence and range operations |
| data_generation/relationship_manager.py | Select child counts and translate confirmed parent keys to mapped values |
| data_generation/data_generator.py | Produce records in bounded batches and check full keys |
| cassandra_client/data_inserter.py | Bind values to a prepared statement and execute conditional writes |
| data_generation/generation_manager.py | Preflight all jobs, then process one table at a time and log totals |
| observability/logging_manager.py | Rich or JSON rendering of structured events |

### Generation and memory

The generator computes counts for the full table using largest-remainder rounding. It draws from the remaining quotas as each row is created. With the sample salary rules, a successful run of 1,000 new rows has 100 missing, 50 zero, 50 outlier and 800 ordinary salary values. The implementation uses Python Decimal for decimal values and normalizes floats to 32-bit before comparing keys.

A batch contains at most batch_size rows, including a shorter final batch. Exact duplicate detection retains a set of full primary keys for the current table. Memory grows with its record count. A parent with children also retains its confirmed keys until its child tables finish. Child counts and inherited values are stored once per contributing parent for the active relationship. This version targets POC-scale workloads. Keep configured text lengths, counts and parallelism appropriate for your container. The implementation caps random string length at 1,000,000, sequence padding at 999, and decimal places at 1,000. Extreme numeric sizes are rejected.

### Write and failure behavior

- Preflight validates all selected rules before preparing writes. It does not predict all key collisions, check rows already stored or guarantee write permissions. Finite key capacity is checked when known. During generation, a maximum of 100 candidate checks per row prevents an endless retry loop. A nearly full key space or restrictive per-category quotas can still exhaust retries.
- The inserter prepares one parameterized INSERT IF NOT EXISTS per table and limits active writes with a worker pool. Each row is a separate conditional write. The Python batch is a memory and concurrency boundary. Conditional writes have overhead but protect existing rows.
- A conflicting key leaves the existing row untouched. A driver error or timeout is counted as unconfirmed because the server may already have accepted the operation. Row conflicts and unconfirmed writes are counted and skipped. Remaining rows, batches and tables continue. Only confirmed parent inserts can contribute children. A failed health probe also stops dispatch before the next batch when the cached status is read.
- Successful writes remain in Cassandra after a partial failure. A rerun generates new random values and can add new rows or encounter conflicts. There is no rollback, resume checkpoint or automatic application-level retry of uncertain writes. Inspect the table and logs before rerunning.
- Initial connection retries are bounded. The driver handles subsequent node reconnection. The health check measures query availability through the shared session. A cached healthy status is no guarantee that the next write succeeds. Normal Python exit stops the monitor and closes the session. Forced termination can leave writes unconfirmed.

### Logs and verification

Set `logging.format` to `rich` for a terminal or `json` for log collection. Logs go to stderr. Use INFO to see run IDs, schema checks, batch counts, elapsed times, table completion and run totals. A completed command can exit with code 0 even when individual rows failed. Check the `partial` field in `run_finished` and review conflict and unconfirmed counts. If run_failed appears, inspect the failing table, the most recent batch_finished event, and the counts for inserted, conflicts and unconfirmed. A timeout may leave a row on the server even if the event is not counted as inserted.

The offline tests use mock sessions and fixtures based on the eleven example tables. They do not write to Cassandra. For a live first run, choose a disposable keyspace with matching empty tables. Start with a small record_count and verify a few results using cqlsh.

```sql
SELECT id, name, salary FROM test_01.table_a LIMIT 5;
SELECT region_id, category, measurement FROM test_01.table_b LIMIT 5;
SELECT device_id, location, recorded_at FROM test_01.table_c LIMIT 5;
SELECT id, latitude, longitude FROM test_01.table_d LIMIT 5;
SELECT id, source_location, destination_location FROM test_01.table_e LIMIT 5;
```
