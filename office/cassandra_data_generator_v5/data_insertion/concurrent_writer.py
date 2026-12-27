from concurrent.futures import ThreadPoolExecutor

from .models import BatchResult


class ConcurrentWriter:
    def __init__(self, session, statement, columns, timeout, concurrency, logger, table):
        self.session = session
        self.statement = statement
        self.names = columns
        self.timeout = timeout
        self.concurrency = concurrency
        self.log = logger
        self.table = table

    def start(self):
        self.pool = ThreadPoolExecutor(max_workers=self.concurrency, thread_name_prefix="insert")
        return self

    def close(self):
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
                if self.log is not None and kind not in outcome.errors:
                    self.log.error(
                        "write_unconfirmed",
                        table=self.table,
                        batch=batch_number,
                        row_index=index,
                        error_type=kind,
                    )
                outcome.errors[kind] = outcome.errors.get(kind, 0) + 1
                outcome.unconfirmed += 1
        return outcome
