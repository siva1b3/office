# Data insertion

`DataInserter` receives a live session, keyspace, table and ordered column names. It prepares one conditional insert per table and uses a bounded worker pool. It requires a session implementing prepare and execute. Execution results must expose was_applied.

```python
from data_insertion import DataInserter

def insert_ids(session, rows):
    with DataInserter(session, "test_01", "table_a", ["id"], concurrency=2) as writer:
        return writer.insert_batch(rows)
```

Calling this function writes data. Supply dictionaries containing UUID values under id. Only the specified columns are bound. If experience has no rule, leave it out of the column list and the row.

| File | Responsibility |
|---|---|
| [data_inserter.py](data_inserter.py) | Prepare the statement and manage the writer context. |
| [statement_builder.py](statement_builder.py) | Quote identifiers, validate names and create placeholders. |
| [concurrent_writer.py](concurrent_writer.py) | Submit individual operations and aggregate outcomes in input order. |
| [models.py](models.py) | Hold counts, applied row indices and exception categories. |
| [exceptions.py](exceptions.py) | Define StatementError for invalid identifiers or column lists. |

Use `result.inserted_indices` to select confirmed parents. Conflicts preserve existing rows. A timeout can leave the result uncertain. Inspect the database before retrying. Change concurrency and timeout through configuration.
