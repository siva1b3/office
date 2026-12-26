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
