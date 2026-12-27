import unittest
from unittest.mock import Mock, call

from cassandra_client.client import CassandraClient
from core.exceptions import HealthCheckError


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.events = Mock()
        life = self.events.lifecycle
        life.connect.return_value = life.session
        self.monitor = self.events.monitor
        self.monitor.status = {"healthy": True}
        self.inspector = Mock()
        self.client = CassandraClient(
            {"health": {}, "schema": {}},
            Mock(),
            life,
            Mock(return_value=self.monitor),
            Mock(return_value=self.inspector),
        )

    def test_shared_session_and_cleanup(self):
        with self.client as client:
            self.assertTrue(client.is_healthy())
            client.get_schema("k", "t")
            self.inspector.get_schema.assert_called_once_with("k", "t")
            self.assertIs(client.session, self.events.lifecycle.session)
            with self.assertRaises(RuntimeError):
                client.__enter__()
            self.events.lifecycle.connect.assert_called_once()
        self.assertEqual(
            self.events.mock_calls[-2:], [call.monitor.stop(), call.lifecycle.shutdown()]
        )
        self.assertFalse(client.is_healthy())
        with self.assertRaises(RuntimeError):
            client.get_schema("k", "t")

    def test_initial_probe_failure_closes_everything(self):
        self.monitor.status = {"healthy": False}
        with self.assertRaises(HealthCheckError), self.client:
            self.fail("unhealthy client entered")
        self.monitor.stop.assert_called_once()
        self.events.lifecycle.shutdown.assert_called_once()

    def test_monitor_cleanup_even_on_interruption(self):
        with self.assertRaises(KeyboardInterrupt), self.client:
            raise KeyboardInterrupt
        self.monitor.stop.assert_called_once()
        self.events.lifecycle.shutdown.assert_called_once()

    def test_shutdown_if_monitor_stop_raises(self):
        self.monitor.stop.side_effect = RuntimeError("monitor")
        with self.assertRaisesRegex(RuntimeError, "monitor"), self.client:
            pass
        self.events.lifecycle.shutdown.assert_called_once()
