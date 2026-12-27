import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

from observability.log_context import LogContext
from observability.logging_manager import LoggingManager


class ContextTests(unittest.TestCase):
    def test_distinct_runs(self):
        self.assertNotEqual(LogContext().run_id, LogContext().run_id)

    def test_thread_correlation_and_binding_isolation(self):
        output = StringIO()
        context = LogContext()
        with LoggingManager({"format": "json"}, context, output) as manager:
            log = manager.get_logger("executor")
            with ThreadPoolExecutor(2) as workers:
                future = workers.submit(log.bind(table="t").info, "work")
                future.result()
            log.info("end")
        start, end = map(json.loads, output.getvalue().splitlines())
        self.assertEqual(start["run_id"], context.run_id)
        self.assertEqual(start["run_id"], end["run_id"])
        self.assertEqual(start["table"], "t")
        self.assertNotIn("table", end)
