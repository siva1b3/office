"""Bounded concurrent conditional inserts on the shared Cassandra session."""

from concurrent.futures import ThreadPoolExecutor

from core.models import BatchResult
from observability.log_events import Event


class CassandraDataInserter:
    @staticmethod
    def _quote(identifier):
        return '"' + identifier.replace('"', '""') + '"'

    def __init__(self, session, keyspace, table, columns, timeout, concurrency, logger):
        self.session = session
        self.names = tuple(columns)
        self.timeout = timeout
        self.log = logger
        self.concurrency = concurrency
        self.table = table
        names = ", ".join(map(self._quote, self.names))
        params = ", ".join("?" for _ in self.names)
        self.statement = session.prepare(
            f"INSERT INTO {self._quote(keyspace)}.{self._quote(table)} ({names}) "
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

    def insert_batch(self, rows, batch_number=1):
        outcome = BatchResult()
        for index, result in enumerate(self.pool.map(self._write, rows)):
            if result is True:
                # Executor.map preserves input order even when requests finish out of order.
                outcome.inserted_indices.append(index)
                outcome.inserted += 1
            elif result is False:
                outcome.conflicts += 1
            else:
                kind = type(result).__name__
                if kind not in outcome.errors:
                    self.log.error(
                        Event.UNCONFIRMED,
                        table=self.table,
                        batch=batch_number,
                        row_index=index,
                        error_type=kind,
                    )
                outcome.errors[kind] = outcome.errors.get(kind, 0) + 1
                outcome.unconfirmed += 1
        return outcome
