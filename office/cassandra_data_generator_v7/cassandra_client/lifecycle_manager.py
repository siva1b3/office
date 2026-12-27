import time

from cassandra.cluster import Cluster, NoHostAvailable
from cassandra.policies import ExponentialReconnectionPolicy


class CassandraLifecycleManager:
    """Owns cluster/session creation, initial retries and shutdown."""

    def __init__(self, config, logger=None):
        self.config = config
        self.log = logger
        self._cluster = None
        self._session = None

    @property
    def session(self):
        if self._session is None:
            raise RuntimeError("Cassandra session has not been established")
        return self._session

    def connect(self, stop_event=None):
        if self._session is not None:
            return self._session

        cfg = self.config
        attempts = cfg["initial_attempts"]
        if attempts < 1:
            raise ValueError("initial_attempts must be at least 1")

        for attempt in range(1, attempts + 1):
            if stop_event is not None and stop_event.is_set():
                raise InterruptedError("Cassandra startup cancelled")
            if self.log:
                self.log.info("cassandra_connecting", attempt=attempt)
            cluster = Cluster(
                contact_points=cfg["contact_points"],
                port=cfg["port"],
                connect_timeout=cfg["connect_timeout"],
                reconnection_policy=ExponentialReconnectionPolicy(
                    cfg["reconnect_base_delay"],
                    cfg["reconnect_max_delay"],
                    max_attempts=None,
                ),
            )

            try:
                # No keyspace: one reusable session for all keyspaces.
                session = cluster.connect()
            except NoHostAvailable as exc:
                cluster.shutdown()
                if self.log:
                    self.log.warning(
                        "cassandra_connection_failed",
                        attempt=attempt,
                        max_attempts=attempts,
                        error_type=type(exc).__name__,
                    )
                if attempt == attempts:
                    raise
                if stop_event is None:
                    time.sleep(cfg["retry_delay"])
                elif stop_event.wait(cfg["retry_delay"]):
                    raise InterruptedError("Cassandra startup cancelled") from exc
            except BaseException:
                cluster.shutdown()
                raise
            else:
                self._cluster = cluster
                self._session = session
                if self.log:
                    self.log.info("cassandra_connected")
                return self._session

    def shutdown(self):
        if self._cluster is not None:
            self._cluster.shutdown()
            self._cluster = None
            self._session = None
            if self.log:
                self.log.info("cassandra_disconnected")
