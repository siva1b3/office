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
