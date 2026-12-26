import atexit
import threading
import time

from cassandra.cluster import Cluster, NoHostAvailable
from cassandra.policies import ExponentialReconnectionPolicy

from cassandra_client import get_logger, load_config


class CassandraLifecycleManager:
    """Owns cluster/session creation, initial retries and shutdown."""

    def __init__(self, config, logger):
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
                self.log.warning(
                    "cassandra_connection_failed",
                    attempt=attempt,
                    max_attempts=attempts,
                    error=str(exc),
                )
                if attempt == attempts:
                    raise
                if stop_event is None:
                    time.sleep(cfg["retry_delay"])
                elif stop_event.wait(cfg["retry_delay"]):
                    raise InterruptedError("Cassandra startup cancelled")
            except BaseException:
                cluster.shutdown()
                raise
            else:
                self._cluster = cluster
                self._session = session
                self.log.info("cassandra_connected")
                return self._session

    def shutdown(self):
        if self._cluster is not None:
            self._cluster.shutdown()
            self._cluster = None
            self._session = None
            self.log.info("cassandra_disconnected")


# Public service interface: one lazily initialized session per process.
_lifecycle = None
_lifecycle_lock = threading.Lock()


def get_session():
    global _lifecycle

    with _lifecycle_lock:
        if _lifecycle is None:
            manager = CassandraLifecycleManager(
                load_config()["cassandra"], get_logger("cassandra.lifecycle")
            )
            manager.connect()
            atexit.register(manager.shutdown)
            _lifecycle = manager

        return _lifecycle.session
