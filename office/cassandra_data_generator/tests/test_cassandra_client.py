from unittest import TestCase
from unittest.mock import Mock

from cassandra_client import CassandraClient, HealthMonitor


class ClientTest(TestCase):
    def test_no_connection_on_creation(self):
        client = CassandraClient({}, Mock())
        client.close()

    def test_failed_probe(self):
        session = Mock()
        session.execute.side_effect = TimeoutError()
        monitor = HealthMonitor(session, {"interval": 10, "timeout": 1}, Mock())
        self.assertFalse(monitor.check()["healthy"])
        with self.assertRaises(RuntimeError):
            monitor.require_healthy()
