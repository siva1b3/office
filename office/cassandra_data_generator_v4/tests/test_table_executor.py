import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.exceptions import HealthCheckError
from core.models import TableJob, TablePlan
from data_generation.generator_registry import GeneratorRegistry
from data_generation.table_executor import TableExecutor
from observability.metrics_collector import MetricsCollector


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        self.log = Mock()
        self.log.bind.return_value = self.log
        self.client = Mock()
        self.client.session.execute.return_value = SimpleNamespace(was_applied=True)
        self.metrics = MetricsCollector()
        self.executor = TableExecutor(
            self.client,
            SimpleNamespace(batch_size=1, concurrency=1, write_timeout=1),
            self.metrics,
            self.log,
            {"progress_every": 10, "slow_batch_ms": 5000},
        )

    def plan(self, n):
        job = TableJob("ks", "demo", None, n, {"id": {"generator": "sequence"}})
        gen = GeneratorRegistry().build("int", job.columns["id"], n)
        return TablePlan(job, {"column_name": ["id"]}, {"id": gen}, ("id",))

    def test_no_work_no_statement(self):
        self.executor.execute(self.plan(0))
        self.client.session.prepare.assert_not_called()
        self.assertEqual(self.metrics.tables["ks.demo"].status, "success")

    def test_progress_sampling_and_errors(self):
        ok = SimpleNamespace(was_applied=True)
        self.client.session.execute.side_effect = [ok, ok, TimeoutError("private"), ok]
        self.executor.execute(self.plan(4))
        self.assertEqual(self.metrics.totals, dict(inserted=3, conflicts=0, unconfirmed=1))
        self.assertEqual(self.log.debug.call_args.kwargs["batch"], 2)
        self.assertEqual(self.log.error.call_args.kwargs["batch"], 3)
        self.assertNotIn("private", str(self.log.mock_calls))
        self.assertEqual(self.metrics.tables["ks.demo"].status, "partial")

    def test_health_failure_retains_counts(self):
        self.client.is_healthy.side_effect = [True, False]
        with self.assertRaises(HealthCheckError):
            self.executor.execute(self.plan(3))
        self.assertEqual(self.metrics.totals["inserted"], 1)
        self.assertEqual(self.metrics.tables["ks.demo"].status, "failed")

    @patch("data_generation.table_executor.monotonic", side_effect=[0, 1, 7, 8])
    def test_slow_batch_always_warns(self, clock):
        self.executor.execute(self.plan(1))
        self.assertTrue(self.log.warning.call_args.kwargs["slow"])
        self.assertEqual(self.metrics.tables["ks.demo"].slow_batches, 1)
