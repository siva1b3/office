# Terminal output

Every completed batch prints one line on stderr. The final table appears in the same terminal. No log or report file is created.

```text
09:51:14  INFO  table_a_child_01   | Batch 01/50 | 100 inserted |  100/4950 |   2.02% |  204 ms
09:51:25  INFO  table_a_child_01   | Batch 50/50 |  50 inserted | 4950/4950 | 100.00% |  102 ms
```

The first count shows confirmed inserts in this batch. The fraction and percentage show cumulative **processed** rows, including conflicts and unconfirmed writes. A 100% progress reading can therefore accompany a partial run. In a narrow terminal, `+50` means 50 confirmed inserts.

## Settings

```yaml
logging:
  level: INFO
  timezone: Asia/Kolkata
  slow_batch_ms: 2000
```

Use DEBUG for extra lifecycle messages. Normal operation always shows every batch. Set timezone to null for local system time. Older format, progress_every and summary_dir settings are accepted for compatibility and have no effect.

## Final report

The report lists each table that started and totals its requested rows, confirmed inserts, conflicts and unconfirmed outcomes. The total time covers the whole run, including connection and validation. Throughput uses confirmed inserts divided by elapsed time. If a run stops midway, only completed batches contribute to the counts. Preflight prints validation status without inserting rows.

See [messages](logging_events.md) and [exit codes](error_handling.md).
