from .concurrent_writer import ConcurrentWriter
from .statement_builder import StatementBuilder


class DataInserter:
    """Prepare once per table and close the worker pool at the end of its scope."""

    def __init__(self, session, keyspace, table, columns, timeout=15, concurrency=8, logger=None):
        self.columns = tuple(columns)
        self.query = StatementBuilder().insert(keyspace, table, self.columns)
        self.session = session
        self.table = table
        self.timeout = timeout
        self.concurrency = concurrency
        self.logger = logger
        self._writer = None

    def __enter__(self):
        if self._writer is not None:
            raise RuntimeError("Writer already active")
        statement = self.session.prepare(self.query)
        writer = ConcurrentWriter(
            self.session,
            statement,
            self.columns,
            self.timeout,
            self.concurrency,
            self.logger,
            self.table,
        )
        self._writer = writer.start()
        return self

    def insert_batch(self, rows, batch_number=1):
        if self._writer is None:
            raise RuntimeError("Use DataInserter inside a with block")
        return self._writer.insert_batch(rows, batch_number)

    def __exit__(self, *args):
        writer, self._writer = self._writer, None
        writer.close()
