# Error handling

| Exit code | Meaning | Action |
|---|---|---|
| 0 | Preflight passed or every attempted write was confirmed | Verify the mode and expected totals |
| 1 | Configuration, connection, schema, generation, shutdown or report error | Find the failed stage or summary_write_failed event |
| 2 | Completed write run with conflicts or unconfirmed rows | Inspect affected tables before deciding whether to rerun |
| 130 | Keyboard interruption during an active run | Check completed batches and account for possible in-flight writes |

Invalid command-line arguments also return 2 through argparse and print usage before a run starts. A malformed main configuration can fail before report settings are available. The fallback logger writes a JSON error to stderr.

## Before inserts

Initial connection attempts are bounded by `initial_attempts` and `retry_delay`. The driver manages subsequent host reconnection. The initial query checks the shared session. Schema validation covers all selected parents and children. If any target fails this stage no rows have been submitted.

Check the target keyspace, column names, types and key mapping when validation fails. The mapped source fields must cover the full parent primary key. A mapped destination cannot also have a generation rule.

## During writes

- Every row has its own `INSERT IF NOT EXISTS`. A conflict preserves the existing row. A timeout may occur after the server applied the write. The application does not automatically replay uncertain operations.
- Row-level conflicts and exceptions are counted while other rows continue. Only confirmed parent inserts contribute children. A failed cached health check stops new dispatch at the next batch boundary.
- A generation, prepare or health failure stops the run. Earlier inserts remain committed. An interrupted batch may have reached Cassandra before its counts became available.
- A failed summary write changes an otherwise successful exit to 1. The final log retains the data outcome. Check directory permissions and free space before considering a rerun.

## Recovery

Keep the run ID and summary. Compare the recorded counts with database evidence in the target test keyspace. The generator does not store row payloads or checkpoints. A rerun can generate new keys and add records. Reconcile uncertain operations before rerunning, or use a fresh disposable test keyspace when an exact clean dataset is required.
