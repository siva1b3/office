import json
from io import StringIO
from unittest import TestCase

from observability import LoggingManager, MetricsCollector


class ObservabilityTest(TestCase):
    def test_run_id_and_masking(self):
        output = StringIO()
        with LoggingManager({"format": "json"}, stream=output) as logs:
            logs.get_logger("test").info("ready", password="private")
            self.assertEqual(MetricsCollector().finish(logs, None, "preflight"), 0)
        first, last = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(first["run_id"], last["run_id"])
        self.assertNotIn("private", output.getvalue())
