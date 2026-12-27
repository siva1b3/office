from core.exceptions import HealthCheckError

from .health_monitor import CassandraHealthMonitor
from .lifecycle_manager import CassandraLifecycleManager
from .schema_inspector import CassandraSchemaInspector


class CassandraClient:
    """The context owns one session and stops its monitor before closing it."""

    def __init__(
        self,
        config,
        logs,
        lifecycle=None,
        monitor_factory=CassandraHealthMonitor,
        inspector_factory=CassandraSchemaInspector,
    ):
        self.config = config
        self.logs = logs
        self.lifecycle = lifecycle or CassandraLifecycleManager(
            config["cassandra"], logs.get_logger("lifecycle")
        )
        self.monitor_factory = monitor_factory
        self.inspector_factory = inspector_factory
        self.monitor = None
        self.inspector = None

    @property
    def session(self):
        return self.lifecycle.session

    def __enter__(self):
        if self.monitor is not None:
            raise RuntimeError("Cassandra client already open")
        session = self.lifecycle.connect()
        try:
            self.monitor = self.monitor_factory(
                session, self.config["health"], self.logs.get_logger("health")
            )
            self.monitor.start()
            if not self.is_healthy():
                raise HealthCheckError("Initial health check failed")
            self.inspector = self.inspector_factory(
                session, self.config["schema"], self.logs.get_logger("schema")
            )
            return self
        except BaseException:
            self.close()
            raise

    def is_healthy(self):
        return self.monitor is not None and self.monitor.status["healthy"] is True

    def get_schema(self, keyspace, table):
        if self.inspector is None:
            raise RuntimeError("Open the Cassandra client before inspecting tables")
        return self.inspector.get_schema(keyspace, table)

    def close(self):
        try:
            if self.monitor is not None:
                self.monitor.stop()
        finally:
            self.monitor = None
            self.inspector = None
            self.lifecycle.shutdown()

    def __exit__(self, *args):
        self.close()
