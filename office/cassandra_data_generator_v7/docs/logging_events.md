# Reading batch messages

| Level | Meaning |
|---|---|
| INFO | The batch completed without conflicts or uncertain writes. |
| WARN | Some keys already existed or the batch reached the configured slow threshold. |
| ERROR | One or more writes were unconfirmed. The same line lists the exception types and their counts. Errors can also indicate a failed connection, invalid schema or stopped table. |

A warning listing unconfigured columns is expected when optional fields have no rule. The insert excludes those fields. This warning alone does not change the exit code.

A conflict leaves an existing row untouched. A timeout can occur after Cassandra accepts a write. Check database evidence before retrying. Only confirmed parent inserts contribute to child generation.

A table with no requested rows has no batches. It still appears in the final summary with zero inserts. With several keyspaces the application qualifies table names to distinguish them.
