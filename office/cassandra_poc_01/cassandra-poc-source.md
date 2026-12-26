# Cassandra POC — Complete source

Direct service interfaces with a minimal main.py. Create each file under /app, keeping paths unchanged.


## `config.yaml`

```yaml
cassandra:
  contact_points:
    - cassandra
  port: 9042
  connect_timeout: 5
  initial_attempts: 5
  retry_delay: 3
  reconnect_base_delay: 1
  reconnect_max_delay: 60

health:
  interval: 5
  timeout: 3

schema:
  timeout: 5

logging:
  level: INFO
  format: rich  # rich for development; json for log collectors
```


## `requirements.txt`

```text
cassandra-driver==3.30.1
pandas==3.1.2
structlog==26.1.0
rich==15.0.0
PyYAML==6.0.3
```


## `observability/__init__.py`

Empty file.


## `observability/logging_manager.py`

```python
import logging
import sys
import threading

import structlog
from rich.console import Console
from rich.logging import RichHandler


class LoggingManager:
    """Configure application and third-party logs in one place."""

    _configured = False
    _lock = threading.Lock()

    @classmethod
    def configure_once(cls, **config):
        with cls._lock:
            if not cls._configured:
                cls.configure(**config)

    @classmethod
    def configure(cls, level="INFO", format="rich"):
        if format not in {"rich", "json"}:
            raise ValueError("Log format must be rich or json")

        shared = [
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
        ]

        if format == "rich":
            handler = RichHandler(
                console=Console(stderr=True),
                show_time=False,
                show_level=False,
                show_path=False,
                markup=False,
            )
            renderer = structlog.dev.ConsoleRenderer(colors=False)
        else:
            handler = logging.StreamHandler(sys.stderr)
            renderer = structlog.processors.JSONRenderer()

        handler.setFormatter(
            structlog.stdlib.ProcessorFormatter(
                foreign_pre_chain=shared,
                processors=[
                    structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                    structlog.processors.format_exc_info,
                    renderer,
                ],
            )
        )

        logging.basicConfig(level=level.upper(), handlers=[handler], force=True)

        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                *shared,
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=False,
        )

        cls._configured = True

    @staticmethod
    def get_logger(name):
        return structlog.get_logger(name)
```


## `cassandra_client/__init__.py`

```python
"""Shared configuration and logging helpers; no services start on import."""

import os
from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=1)
def load_config():
    default_path = Path(__file__).resolve().parents[1] / "config.yaml"
    path = Path(os.getenv("CASSANDRA_CONFIG", str(default_path)))
    with path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a YAML mapping")
    return config


def get_logger(name):
    from observability.logging_manager import LoggingManager

    LoggingManager.configure_once(**load_config()["logging"])
    return LoggingManager.get_logger(name)
```


## `cassandra_client/lifecycle_manager.py`

```python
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
```


## `cassandra_client/health_monitor.py`

```python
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
```


## `cassandra_client/schema_inspector.py`

```python
import time

import pandas as pd

from cassandra_client import get_logger, load_config


class CassandraSchemaInspector:
    """Read live column metadata without accessing application rows."""

    QUERY = """
        SELECT keyspace_name, table_name, column_name,
               type, kind, position, clustering_order
        FROM system_schema.columns
        WHERE keyspace_name = %s AND table_name = %s
    """

    def __init__(self, session, config, logger):
        self.session = session
        self.timeout = config["timeout"]
        self.log = logger

        if self.timeout <= 0:
            raise ValueError("Schema query timeout must be positive")

    def get_schema(self, keyspace, table):
        if not keyspace or not table:
            raise ValueError("Keyspace and table must be specified")

        started = time.monotonic()
        try:
            rows = self.session.execute(
                self.QUERY, (keyspace, table), timeout=self.timeout
            )

            records = [
                {
                    "keyspace": row.keyspace_name,
                    "table": row.table_name,
                    "column_name": row.column_name,
                    "data_type": row.type,
                    "column_kind": row.kind,
                    "position": row.position,
                    "clustering_order": row.clustering_order,
                    "is_primary_key": row.kind in ("partition_key", "clustering"),
                }
                for row in rows
            ]

            if not records:
                raise ValueError(f"Schema not found or not visible: {keyspace}.{table}")

            order = {
                "partition_key": 0,
                "clustering": 1,
                "static": 2,
                "regular": 3,
            }

            df = pd.DataFrame(records)
            df = (
                df.assign(_order=df["column_kind"].map(order))
                .sort_values(["_order", "position", "column_name"])
                .drop(columns="_order")
                .reset_index(drop=True)
            )

        except Exception:
            self.log.exception("schema_inspection_failed", keyspace=keyspace, table=table)
            raise

        self.log.info(
            "schema_inspected",
            keyspace=keyspace,
            table=table,
            column_count=len(df),
            latency_ms=round((time.monotonic() - started) * 1000, 2),
        )
        return df


def get_schema(session, keyspace, table):
    """Public service interface for inspecting any table."""
    inspector = CassandraSchemaInspector(
        session, load_config()["schema"], get_logger("cassandra.schema")
    )
    return inspector.get_schema(keyspace, table)
```


## `main.py`

```python
from cassandra_client.lifecycle_manager import get_session
from cassandra_client.health_monitor import is_healthy
from cassandra_client.schema_inspector import get_schema


if __name__ == "__main__":
    session = get_session()

    if is_healthy(session):
        df = get_schema(session, "test_01", "table_a")
        print(df.to_string(index=False))
    else:
        raise SystemExit("Cassandra is unavailable")
```


## `tests/__init__.py`

Empty file.


## `tests/test_lifecycle_manager.py`

```python
import threading
import unittest
from unittest.mock import Mock, patch

from cassandra.cluster import NoHostAvailable
from cassandra_client.lifecycle_manager import CassandraLifecycleManager


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "contact_points": ["cassandra"], "port": 9042,
            "connect_timeout": 5, "initial_attempts": 2,
            "retry_delay": 0, "reconnect_base_delay": 1,
            "reconnect_max_delay": 60,
        }
        self.manager = CassandraLifecycleManager(self.config, Mock())

    @patch("cassandra_client.lifecycle_manager.Cluster")
    def test_session_reused_and_shutdown(self, cluster_cls):
        cluster = cluster_cls.return_value
        session = self.manager.connect()
        self.assertIs(self.manager.session, session)
        self.assertIs(self.manager.connect(), session)
        cluster.connect.assert_called_once_with()
        self.manager.shutdown()
        cluster.shutdown.assert_called_once()
        with self.assertRaises(RuntimeError):
            _ = self.manager.session

    @patch("cassandra_client.lifecycle_manager.Cluster")
    def test_initial_failure_retried(self, cluster_cls):
        failed, healthy = Mock(), Mock()
        failed.connect.side_effect = NoHostAvailable("offline", {})
        cluster_cls.side_effect = [failed, healthy]
        self.assertIs(self.manager.connect(), healthy.connect.return_value)
        failed.shutdown.assert_called_once()
        self.manager.shutdown()

    @patch("cassandra_client.lifecycle_manager.Cluster")
    def test_exhausted_retries(self, cluster_cls):
        cluster = cluster_cls.return_value
        cluster.connect.side_effect = NoHostAvailable("offline", {})
        with self.assertRaises(NoHostAvailable):
            self.manager.connect()
        self.assertEqual(cluster_cls.call_count, 2)
        self.assertEqual(cluster.shutdown.call_count, 2)

    @patch("cassandra_client.lifecycle_manager.Cluster")
    def test_cancelled_startup(self, cluster_cls):
        event = threading.Event()
        event.set()
        with self.assertRaises(InterruptedError):
            self.manager.connect(stop_event=event)
        cluster_cls.assert_not_called()

    @patch("cassandra_client.lifecycle_manager.atexit.register")
    @patch("cassandra_client.lifecycle_manager.get_logger")
    @patch("cassandra_client.lifecycle_manager.load_config")
    @patch("cassandra_client.lifecycle_manager.CassandraLifecycleManager")
    def test_public_session_is_lazy_and_reused(
        self, manager_cls, load_config, get_logger, register
    ):
        from cassandra_client import lifecycle_manager as module

        load_config.return_value = {"cassandra": self.config}
        manager = manager_cls.return_value
        with patch.object(module, "_lifecycle", None):
            self.assertIs(module.get_session(), manager.session)
            self.assertIs(module.get_session(), manager.session)

        manager_cls.assert_called_once()
        manager.connect.assert_called_once_with()
        register.assert_called_once_with(manager.shutdown)

    def test_main_import_does_not_start_services(self):
        import runpy

        with patch("cassandra_client.lifecycle_manager.get_session") as get_session:
            runpy.run_module("main", run_name="main_import_test")
            get_session.assert_not_called()
```


## `tests/test_health_monitor.py`

```python
import unittest
from unittest.mock import Mock, patch

from cassandra_client.health_monitor import CassandraHealthMonitor


class HealthTests(unittest.TestCase):
    def test_health_failure_and_recovery(self):
        session = Mock()
        monitor = CassandraHealthMonitor(session, {"interval": 5, "timeout": 3}, Mock())

        self.assertTrue(monitor.check()["healthy"])
        session.execute.side_effect = RuntimeError("offline")
        self.assertFalse(monitor.check()["healthy"])
        self.assertEqual(monitor.status["error"], "offline")
        session.execute.side_effect = None
        self.assertTrue(monitor.check()["healthy"])

    def test_empty_health_query(self):
        session = Mock()
        session.execute.return_value.one.return_value = None
        monitor = CassandraHealthMonitor(session, {"interval": 5, "timeout": 3}, Mock())
        self.assertFalse(monitor.check()["healthy"])

    def test_monitor_starts_and_stops(self):
        monitor = CassandraHealthMonitor(Mock(), {"interval": 5, "timeout": 3}, Mock())
        monitor.start()
        monitor.stop()
        self.assertIsNone(monitor._thread)

    @patch("cassandra_client.health_monitor.atexit.register")
    @patch("cassandra_client.health_monitor.get_logger")
    @patch("cassandra_client.health_monitor.load_config")
    def test_public_health_returns_known_boolean(self, load_config, get_logger, register):
        from cassandra_client import health_monitor as module

        load_config.return_value = {"health": {"interval": 60, "timeout": 3}}
        session = Mock()
        with patch.object(module, "_monitor", None):
            try:
                self.assertIs(module.is_healthy(session), True)
                session.execute.assert_called_once()
                self.assertIs(module.is_healthy(session), True)
                session.execute.assert_called_once()
                with self.assertRaises(ValueError):
                    module.is_healthy(Mock())
                register.assert_called_once_with(module._monitor.stop)
            finally:
                if module._monitor:
                    module._monitor.stop()

    @patch("cassandra_client.health_monitor.atexit.register")
    @patch("cassandra_client.health_monitor.get_logger")
    @patch("cassandra_client.health_monitor.load_config")
    def test_public_health_returns_false_on_first_failure(
        self, load_config, get_logger, register
    ):
        from cassandra_client import health_monitor as module

        load_config.return_value = {"health": {"interval": 60, "timeout": 3}}
        session = Mock()
        session.execute.side_effect = RuntimeError("offline")
        with patch.object(module, "_monitor", None):
            try:
                self.assertIs(module.is_healthy(session), False)
            finally:
                if module._monitor:
                    module._monitor.stop()
```


## `tests/test_schema_inspector.py`

```python
import unittest
from collections import namedtuple
from unittest.mock import Mock, patch

from cassandra_client.schema_inspector import CassandraSchemaInspector

Row = namedtuple(
    "Row", "keyspace_name table_name column_name type kind position clustering_order"
)


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.inspector = CassandraSchemaInspector(
            self.session, {"timeout": 5}, Mock()
        )

    def test_composite_key_order(self):
        self.session.execute.return_value = [
            Row("test_01", "table_c", "temperature", "float", "regular", -1, "none"),
            Row("test_01", "table_c", "location", "text", "partition_key", 1, "none"),
            Row("test_01", "table_c", "device_id", "int", "partition_key", 0, "none"),
            Row("test_01", "table_c", "recorded_at", "timestamp", "clustering", 0, "asc"),
        ]
        df = self.inspector.get_schema("test_01", "table_c")
        self.assertEqual(
            df["column_name"].tolist(),
            ["device_id", "location", "recorded_at", "temperature"],
        )
        self.assertEqual(df["is_primary_key"].tolist(), [True, True, True, False])
        self.session.execute.assert_called_once_with(
            self.inspector.QUERY, ("test_01", "table_c"), timeout=5
        )

    def test_missing_table(self):
        self.session.execute.return_value = []
        with self.assertRaises(ValueError):
            self.inspector.get_schema("test_01", "missing")

    def test_database_error_propagates(self):
        self.session.execute.side_effect = RuntimeError("offline")
        with self.assertRaisesRegex(RuntimeError, "offline"):
            self.inspector.get_schema("test_01", "table_a")

    def test_uuid_primary_key(self):
        self.session.execute.return_value = [
            Row("test_01", "table_a", "id", "uuid", "partition_key", 0, "none"),
            Row("test_01", "table_a", "salary", "decimal", "regular", -1, "none"),
        ]
        df = self.inspector.get_schema("test_01", "table_a")
        self.assertEqual(df["data_type"].tolist(), ["uuid", "decimal"])
        self.assertEqual(df["is_primary_key"].tolist(), [True, False])

    def test_two_clustering_columns(self):
        self.session.execute.return_value = [
            Row("test_01", "table_b", "measurement", "float", "clustering", 1, "desc"),
            Row("test_01", "table_b", "region_id", "int", "partition_key", 0, "none"),
            Row("test_01", "table_b", "category", "text", "clustering", 0, "asc"),
        ]
        df = self.inspector.get_schema("test_01", "table_b")
        self.assertEqual(df["column_name"].tolist(), ["region_id", "category", "measurement"])
        self.assertEqual(df["clustering_order"].tolist(), ["none", "asc", "desc"])

    @patch("cassandra_client.schema_inspector.get_logger")
    @patch("cassandra_client.schema_inspector.load_config")
    def test_public_schema_service(self, load_config, get_logger):
        from cassandra_client.schema_inspector import get_schema

        load_config.return_value = {"schema": {"timeout": 5}}
        self.session.execute.return_value = [
            Row("test_01", "table_a", "id", "uuid", "partition_key", 0, "none"),
        ]
        df = get_schema(self.session, "test_01", "table_a")
        self.assertEqual(df["column_name"].tolist(), ["id"])

    def test_main_uses_only_public_services(self):
        import runpy

        session = Mock()
        dataframe = Mock()
        with (
            patch("cassandra_client.lifecycle_manager.get_session", return_value=session) as connect,
            patch("cassandra_client.health_monitor.is_healthy", return_value=True) as healthy,
            patch("cassandra_client.schema_inspector.get_schema", return_value=dataframe) as schema,
            patch("builtins.print") as output,
        ):
            runpy.run_module("main", run_name="__main__")
            connect.assert_called_once_with()
            healthy.assert_called_once_with(session)
            schema.assert_called_once_with(session, "test_01", "table_a")
            dataframe.to_string.assert_called_once_with(index=False)
            output.assert_called_once()
```


## `tests/test_logging_manager.py`

```python
import io
import json
import logging
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import structlog
from observability.logging_manager import LoggingManager


class LoggingTests(unittest.TestCase):
    def test_json_logging(self):
        stream = io.StringIO()
        root = logging.getLogger()
        old_handlers, old_level = root.handlers[:], root.level
        old_configured = LoggingManager._configured
        try:
            with redirect_stderr(stream):
                LoggingManager.configure(format="json")
                LoggingManager.get_logger("test").info("test_event", count=3)
                logging.getLogger("driver").info("driver_event")
            events = [json.loads(line) for line in stream.getvalue().splitlines()]
            self.assertEqual(events[0]["event"], "test_event")
            self.assertEqual(events[0]["count"], 3)
            self.assertEqual(events[1]["event"], "driver_event")
        finally:
            for handler in root.handlers[:]:
                root.removeHandler(handler)
                handler.close()
            root.handlers = old_handlers
            root.setLevel(old_level)
            structlog.reset_defaults()
            LoggingManager._configured = old_configured

    def test_invalid_format(self):
        with self.assertRaises(ValueError):
            LoggingManager.configure(format="invalid")

    def test_configure_once(self):
        with patch.object(LoggingManager, "_configured", False):
            def mark_configured(**_kwargs):
                LoggingManager._configured = True

            with patch.object(LoggingManager, "configure", side_effect=mark_configured) as configure:
                LoggingManager.configure_once(level="INFO", format="rich")
                LoggingManager.configure_once(level="INFO", format="rich")
                configure.assert_called_once_with(level="INFO", format="rich")
```


## `README.md`

```markdown
# Cassandra POC — Direct component services

Four independent OOP components: LoggingManager,
CassandraLifecycleManager, CassandraHealthMonitor, CassandraSchemaInspector.

## Setup

Inside the existing Python container, install PyYAML, which was not
present in the supplied pip list:

    pip install PyYAML==6.0.3

For an offline container use a compatible local wheel with pip --no-index.
For a fresh compatible environment use requirements.txt.

Set the Docker service name or host IP and port in config.yaml.
The POC assumes Cassandra 3.x or newer and no authentication or TLS.
Optionally set CASSANDRA_CONFIG to use a different configuration file.

## Run

    python main.py

Change the keyspace and table name directly in main.py. The lifecycle
manager does not select a default keyspace.

The entry point does only three things:
1. get_session(): obtain the shared session.
2. is_healthy(session): get the health boolean.
3. get_schema(session, keyspace, table): retrieve and print a DataFrame.

## Service contracts

- **get_session():** creates the process's shared session on its first call.
  Initial connection attempts are bounded and synchronous. After connection
  succeeds, the driver's reconnection policy handles node outages.
- **is_healthy(session):** performs an immediate health check on the first call,
  then starts an independent monitor that polls on the configured interval.
  Subsequent calls return the latest cached boolean. This convenience API is
  designed for one session per process. A passing query does not prove every
  Cassandra node or replica is healthy.
- **get_schema(session, keyspace, table):** uses the provided session to query
  system_schema.columns, without reading application table rows. Primary
  key positions are zero-based; non-key positions are normally -1.
- **LoggingManager:** configures Rich or JSON logging on the first service use.
  Logs go to stderr, DataFrames to stdout. Set logging.format to json for log
  collectors.

No connection, logging configuration or thread starts on module import.
Shared YAML loading lives in cassandra_client/__init__.py, without a new
services layer. Each class can still be instantiated directly for dependency
injection and testing.

The example is intentionally one-shot: it prints the schema and exits.
In a long-lived consumer the monitor keeps polling while the process runs.
Normal Python exit runs registered cleanup callbacks in reverse order, so
the monitor stops before the lifecycle manager closes the cluster.
There is no SIGTERM handler in this minimal POC; a production service should
own explicit process shutdown and call monitor.stop() and lifecycle.shutdown()
in that order.

## Test

    python -m unittest discover -s tests -v

Unit tests use mocked Cassandra sessions. Live integration testing,
authentication, TLS, full-cluster health, and production shutdown
orchestration are outside this POC.
```
