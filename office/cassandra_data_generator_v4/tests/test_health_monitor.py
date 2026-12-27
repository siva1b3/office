import unittest
from unittest.mock import Mock

from cassandra_client.health_monitor import CassandraHealthMonitor


class HealthTests(unittest.TestCase):
    def test_health_failure_and_recovery(self):
        session = Mock()
        monitor = CassandraHealthMonitor(session, {"interval": 5, "timeout": 3}, Mock())

        self.assertTrue(monitor.check()["healthy"])
        session.execute.side_effect = RuntimeError("offline")
        self.assertFalse(monitor.check()["healthy"])
        self.assertEqual(monitor.status["error"], "RuntimeError")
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

    def test_cached_health_and_idempotent_start(self):
        session = Mock()
        monitor = CassandraHealthMonitor(session, {"interval": 60, "timeout": 2}, Mock())
        self.addCleanup(monitor.stop)
        monitor.start()
        monitor.start()
        self.assertTrue(monitor.status["healthy"])
        session.execute.assert_called_once()
        copy = monitor.status
        copy["healthy"] = False
        self.assertTrue(monitor.status["healthy"])

    def test_first_failure_then_recovery_logged(self):
        session = Mock()
        session.execute.side_effect = RuntimeError("offline")
        log = Mock()
        monitor = CassandraHealthMonitor(session, {"interval": 60, "timeout": 2}, log)
        self.addCleanup(monitor.stop)
        monitor.start()
        self.assertFalse(monitor.status["healthy"])
        session.execute.side_effect = None
        monitor.check()
        self.assertTrue(log.info.call_args.kwargs["recovered"])
