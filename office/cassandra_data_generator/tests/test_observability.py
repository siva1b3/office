from io import StringIO
from unittest import TestCase

from observability import LoggingManager, MetricsCollector


class ObservabilityTest(TestCase):
    def test_short_final_batch_and_partial_result(self):
        output = StringIO()
        with LoggingManager({}, stream=output) as logs:
            log = logs.get_logger("test").bind(table="items")
            metrics = MetricsCollector()
            with metrics.table("k.items", 105, log, 100) as stats:
                metrics.batch(stats, log, dict(inserted=99, conflicts=1, unconfirmed=0), {}, 200)
                metrics.batch(
                    stats,
                    log,
                    dict(inserted=4, conflicts=0, unconfirmed=1),
                    {"TimeoutError": 1},
                    185,
                )
            self.assertEqual(metrics.finish(logs, "write"), 2)
        text = output.getvalue()
        self.assertEqual(text.count("Batch "), 2)
        for expected in (
            "WARN",
            "Batch 01/02",
            "1 conflict",
            "ERROR",
            "Batch 02/02",
            "4 inserted",
            "105/105",
            "TimeoutError",
            "TOTAL",
            "103",
            "PARTIAL",
        ):
            self.assertIn(expected, text)
        self.assertNotIn("run_id", text)
