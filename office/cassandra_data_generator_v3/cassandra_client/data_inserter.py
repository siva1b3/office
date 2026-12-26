"""Bounded concurrent conditional inserts on the shared Cassandra session."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field


def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


@dataclass
class BatchResult:
    inserted: int = 0
    conflicts: int = 0
    unconfirmed: int = 0
    inserted_indices: list[int] = field(default_factory=list, repr=False)

    @property
    def counts(self):
        return dict(inserted=self.inserted, conflicts=self.conflicts, unconfirmed=self.unconfirmed)


class CassandraDataInserter:
    def __init__(self, session, keyspace, table, columns, timeout, concurrency, logger):
        self.session = session
        self.names = tuple(columns)
        self.timeout = timeout
        self.log = logger
        self.concurrency = concurrency
        self.table = table
        names = ", ".join(map(quote, self.names))
        params = ", ".join("?" for _ in self.names)
        self.statement = session.prepare(
            f"INSERT INTO {quote(keyspace)}.{quote(table)} ({names}) "
            f"VALUES ({params}) IF NOT EXISTS"
        )

    def __enter__(self):
        self.pool = ThreadPoolExecutor(max_workers=self.concurrency, thread_name_prefix="insert")
        return self

    def __exit__(self, *args):
        self.pool.shutdown(wait=True)

    def _write(self, row):
        params = tuple(row[name] for name in self.names)
        try:
            result = self.session.execute(self.statement, params, timeout=self.timeout)
            return result.was_applied
        except Exception as exc:
            # A timeout can leave the server-side outcome unknown.
            return exc

    def insert_batch(self, rows):
        outcome = BatchResult()
        for index, result in enumerate(self.pool.map(self._write, rows)):
            if result is True:
                # Executor.map preserves input order even when requests finish out of order.
                outcome.inserted_indices.append(index)
                outcome.inserted += 1
            elif result is False:
                outcome.conflicts += 1
            else:
                if outcome.unconfirmed == 0:
                    self.log.error("write_unconfirmed", table=self.table, batch_index=index,
                                   error_type=type(result).__name__, error=str(result))
                outcome.unconfirmed += 1
        return outcome
