# Observability

`LoggingManager` writes to the terminal. `MetricsCollector` tracks completed batches, per-table outcomes and run time. Install Rich and structlog. The selected time zone also needs system zone data or the pinned tzdata package.

```python
from observability import LoggingManager, MetricsCollector

with LoggingManager({"timezone": "Asia/Kolkata"}) as logs:
    metrics = MetricsCollector()
    log = logs.get_logger("demo").bind(table="example")
    with metrics.table("demo.example", 3, log, 3) as stats:
        counts = {"inserted": 3, "conflicts": 0, "unconfirmed": 0}
        metrics.batch(stats, log, counts, {}, 42.0)
    metrics.finish(logs, "write")
```

This example uses simulated counts. It creates no files.

| Change | File |
|---|---|
| Component loggers and driver warnings | [logging_manager.py](logging_manager.py) |
| Timestamp and time zone | [log_context.py](log_context.py) |
| Batch layout, warning text and colours | [log_formatter.py](log_formatter.py) |
| Sensitive field masking | [log_sanitizer.py](log_sanitizer.py) |
| Batch counts, severity and exit codes | [metrics_collector.py](metrics_collector.py) |
| Final table and totals | [run_summary.py](run_summary.py) |

A warning naming omitted columns is informational. Conflicts and unconfirmed writes produce partial completion. Progress measures processed rows. Use the Inserted column for confirmed additions. Keep row values and raw driver messages out of log calls. See the [terminal guide](../docs/observability.md).
