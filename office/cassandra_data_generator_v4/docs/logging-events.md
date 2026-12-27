# Log event reference

The event name is the stable filter key. JSON output adds `timestamp` in UTC, `level`, `component` and `run_id`. Use `target` for a qualified name during planning. Schema and write events use separate `keyspace` and `table` fields.

| Event | What to inspect |
|---|---|
| run_started | Mode is preflight or write |
| cassandra_connecting | Current connection attempt |
| cassandra_connection_failed | Exception type and remaining retry budget from attempt and max_attempts |
| cassandra_connected, cassandra_disconnected | Session lifetime |
| driver_message | Cassandra logger name, source location and exception category when present |
| health_monitor_started, health_monitor_stopped | Background monitor lifetime |
| cassandra_health | Health flag, latency, check time, recovery flag on success and exception type on failure |
| schema_inspected, schema_inspection_failed | Metadata lookup, target, column count or failure category |
| table_validated, validation_failed | Target, primary key, maximum rows or validation reason |
| preflight_finished | Number of planned tables and maximum workload |
| table_started | Actual target for a single table |
| batch_finished | One-based batch, progress, elapsed milliseconds, slow flag and outcome counts |
| write_unconfirmed | First occurrence of each exception type per batch, with zero-based row_index |
| parents_skipped_for_children | Number of parents excluded because their inserts were unconfirmed or conflicted |
| children_planned | Confirmed parents, parents contributing zero rows and total requested children |
| table_finished | Status, counts, error categories, throughput and timings |
| table_failed | Last completed counts, exception type and next batch number |
| summary_write_failed | Error writing the report file |
| run_finished | Successful or partial completion, counts, elapsed time, summary location and exit code |
| run_failed, run_interrupted | Stage and available outcomes before termination |

## Example

The following fields show a batch that requires inspection. The 98 inserts, one existing key and one uncertain outcome account for all 100 inputs.

```json
{
  "event": "batch_finished",
  "level": "warning",
  "component": "executor",
  "run_id": "example-run",
  "keyspace": "test_01",
  "table": "table_b",
  "batch": 1,
  "rows": 100,
  "inserted": 98,
  "conflicts": 1,
  "unconfirmed": 1,
  "errors": {"TimeoutError": 1},
  "progress_pct": 100.0
}
```

Progress reaching 100% means all requested rows received a recorded outcome. Use the three outcome counters to decide whether the load succeeded.
