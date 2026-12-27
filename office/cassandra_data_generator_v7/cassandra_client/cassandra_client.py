from .lifecycle_manager import CassandraLifecycleManager


class CassandraClient:
    """A context owns one cluster. The returned session can serve multiple keyspaces."""

    def __init__(self, config, logger=None):
        self._lifecycle = CassandraLifecycleManager(config, logger)

    def connect(self, stop_event=None):
        return self._lifecycle.connect(stop_event)

    def close(self):
        self._lifecycle.shutdown()

    def __enter__(self):
        return self.connect()

    def __exit__(self, *args):
        self.close()
