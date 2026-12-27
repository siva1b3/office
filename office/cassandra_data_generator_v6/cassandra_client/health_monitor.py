import threading
import time
from datetime import UTC, datetime

from .exceptions import HealthCheckError


class HealthMonitor:
    """Periodically checks query availability with the existing session."""

    def __init__(self, session, config, logger=None):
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
            error = type(exc).__name__

        status = {
            "healthy": healthy,
            "latency_ms": round((time.monotonic() - started) * 1000, 2),
            "checked_at": datetime.now(UTC).isoformat(),
            "error": error,
        }

        with self._lock:
            previous = self._status["healthy"]
            self._status = status

        if self.log:
            if healthy:
                emit = self.log.debug if previous else self.log.info
                emit("cassandra_health", recovered=previous is False, **status)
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
        self._thread = threading.Thread(target=self._run, name="cassandra-health", daemon=True)
        self._thread.start()
        if self.log:
            self.log.info("health_monitor_started")

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join()
            self._thread = None
            if self.log:
                self.log.info("health_monitor_stopped")

    def require_healthy(self):
        if self.status["healthy"] is not True:
            raise HealthCheckError("Cassandra health check failed")

    def __enter__(self):
        try:
            self.start()
            self.require_healthy()
            return self
        except BaseException:
            self.stop()
            raise

    def __exit__(self, *args):
        self.stop()
