import atexit
import threading
import time
from datetime import datetime, timezone

from cassandra_client import get_logger, load_config


class CassandraHealthMonitor:
    """Periodically checks query availability with the existing session."""

    def __init__(self, session, config, logger):
        self.session = session
        self.interval = config["interval"]
        self.timeout = config["timeout"]
        self.log = logger

        if self.interval <= 0 or self.timeout <= 0:
            raise ValueError("Health interval and timeout must be positive")

        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self._status = {"healthy": None}

    @property
    def status(self):
        with self._lock:
            return self._status.copy()

    def check(self):
        started = time.monotonic()
        error = None
        try:
            row = self.session.execute(
                "SELECT release_version FROM system.local",
                timeout=self.timeout,
            ).one()
            if row is None:
                raise RuntimeError("Health query returned no row")
            healthy = True
        except Exception as exc:
            healthy = False
            error = str(exc)

        status = {
            "healthy": healthy,
            "latency_ms": round((time.monotonic() - started) * 1000, 2),
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "error": error,
        }

        with self._lock:
            self._status = status

        if healthy:
            self.log.info("cassandra_health", **status)
        else:
            self.log.warning("cassandra_health", **status)

        return status.copy()

    def _run(self):
        while not self._stop.wait(self.interval):
            self.check()

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        # Establish a known boolean before the background loop starts.
        self.check()
        self._thread = threading.Thread(
            target=self._run, name="cassandra-health", daemon=True
        )
        self._thread.start()
        self.log.info("health_monitor_started")

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join()
            self._thread = None
            self.log.info("health_monitor_stopped")


# Independent monitor for the shared session; the first call starts it.
_monitor = None
_monitor_lock = threading.Lock()


def is_healthy(session):
    global _monitor

    with _monitor_lock:
        if _monitor is None:
            monitor = CassandraHealthMonitor(
                session, load_config()["health"], get_logger("cassandra.health")
            )
            monitor.start()
            atexit.register(monitor.stop)
            _monitor = monitor
        elif _monitor.session is not session:
            raise ValueError("Health monitor is already bound to a different session")

        return _monitor.status["healthy"] is True
