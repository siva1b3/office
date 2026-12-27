# Observability

Use the run ID to connect startup, schema validation, progress, health events and shutdown. Each CLI invocation creates a new ID. The health thread receives a logger with the same context.

## Configuration

```yaml
logging:
  level: INFO
  format: rich
  progress_every: 10
  slow_batch_ms: 2000
  summary_dir: reports
```

| Setting | Behaviour |
|---|---|
| level | DEBUG includes all batches and every successful probe. INFO includes progress and final totals. WARNING and higher can hide successful runs. |
| format | rich renders terminal output. json emits one JSON object per line on stderr. |
| progress_every | Show the first, last and every Nth successful batch at INFO. Must be a positive integer. |
| slow_batch_ms | A batch reaching this write duration logs at WARNING. Conflicts and unconfirmed writes also bypass progress sampling. |
| summary_dir | Each run writes a separate JSON file relative to the selected configuration file unless an absolute directory is supplied. Set to null to disable file output. |

To retain JSON events, set `format: json` and run `python main.py --preflight 2> preflight.jsonl`. Use another filename for a write run. The summary file is independent of log filtering.

## Finding a problem

1. Open the last run event and check `exit_code`, `status`, `run_id` and `summary_path`.
2. In the summary, look for a table with `unconfirmed`, `conflicts` or a failed status. The `errors` mapping groups unconfirmed outcomes by exception class.
3. Filter events by run ID, keyspace and table. Use the batch number to connect `write_unconfirmed` with `batch_finished`. A zero-based row index identifies the first example of each error type within a batch. The logs omit raw records.
4. Check the health events around the same timestamp. Probe latency is measured separately from write duration.

## Metric definitions

| Field | Meaning |
|---|---|
| planned_tables, max_rows | Target count and upper bound after all schema checks pass |
| requested | Actual per-table target after child counts are drawn |
| inserted | Confirmed applied conditional inserts |
| conflicts | Existing keys that Cassandra left untouched |
| unconfirmed | Writes whose outcome the application cannot establish |
| attempted | Sum of the previous three counters for batches that returned a result |
| progress_pct | Completed batch outcomes divided by requested rows, expressed as a percentage |
| inserted_per_s | Confirmed inserts divided by wall time for the run or table |
| write_ms, max_batch_ms | Accumulated and longest batch write times in milliseconds for one table |
| slow_batches | Number of completed batches meeting the configured duration threshold |
| elapsed_s | Wall duration measured with a monotonic clock |

The summary is written via a temporary file in the target directory and renamed after completion. Preflight reports contain planning totals and an empty table-results mapping. A failed run may include only the tables that started. Reports are local files. Choose a persistent directory if the container is ephemeral and manage retention externally.

## Data handling

Application logs exclude generated values, CQL parameters and raw driver error text. Driver warnings and errors retain source, origin and available exception class. The sanitizer masks common secret fields and credential patterns. Avoid putting secrets in names or arbitrary text. Existing third-party handlers in an embedding process remain under that process's control.

To keep a local log file, create the logs directory if needed and redirect stderr with `python main.py --preflight 2> logs/preflight.jsonl` while using JSON format. The application writes summaries to reports by default.
