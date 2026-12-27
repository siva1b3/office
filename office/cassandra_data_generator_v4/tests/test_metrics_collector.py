import unittest
from unittest.mock import Mock

from core.models import BatchResult
from observability.metrics_collector import MetricsCollector


class MetricsTests(unittest.TestCase):
    def test_counts_rate_latency_and_errors(self):
        metrics = MetricsCollector(Mock(side_effect=[10, 12]))
        first = metrics.begin("k.a", 6)
        first.record(BatchResult(1, 1, 1, errors={"TimeoutError": 1}), 20, True)
        first.record(BatchResult(2, 0, 1, errors={"TimeoutError": 1}), 3, False)
        metrics.begin("k.b", 1).record(BatchResult(1), 5, False)
        result = metrics.snapshot()
        self.assertEqual(result["attempted"], 7)
        self.assertEqual(result["inserted_per_s"], 2)
        self.assertEqual(result["slow_batches"], 1)
        self.assertEqual(result["tables"]["k.a"]["max_batch_ms"], 20)
        self.assertEqual(first.errors, {"TimeoutError": 2})
        self.assertEqual(metrics.totals, dict(inserted=4, conflicts=1, unconfirmed=2))

    def test_zero_time_and_duplicate(self):
        metrics = MetricsCollector(lambda: 1)
        self.assertEqual(metrics.snapshot()["inserted_per_s"], 0)
        metrics.begin("ks.t", 0)
        with self.assertRaises(ValueError):
            metrics.begin("ks.t", 5)
