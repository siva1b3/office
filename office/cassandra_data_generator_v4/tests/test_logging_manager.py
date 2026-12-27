import io
import json
import logging
import unittest

from observability.logging_manager import LoggingManager


class LoggingTests(unittest.TestCase):
    def test_json_logging(self):
        stream = io.StringIO()
        root = logging.getLogger()
        handlers = root.handlers[:]
        driver = logging.getLogger("cassandra")
        old = driver.handlers[:]
        with LoggingManager({"format": "json"}, stream=stream) as logs:
            logs.get_logger("test").info("test_event", count=3)
            logging.getLogger("cassandra.test").warning("private query")
        events = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual(events[0]["event"], "test_event")
        self.assertEqual(events[0]["count"], 3)
        self.assertEqual(events[1]["event"], "driver_message")
        self.assertNotIn("private query", stream.getvalue())
        self.assertEqual(events[0]["run_id"], events[1]["run_id"])
        self.assertEqual(driver.handlers, old)
        self.assertEqual(root.handlers, handlers)

    def test_invalid_format(self):
        for config in ({"level": "bogus"}, {"format": "invalid"}):
            with self.assertRaises(ValueError):
                LoggingManager(config)

    def test_rich_and_filter(self):
        stream = io.StringIO()
        with LoggingManager({"format": "rich", "level": "WARNING"}, stream=stream) as logs:
            log = logs.get_logger("test")
            log.info("hidden")
            log.warning("visible", password="secret-value")
        self.assertIn("visible", stream.getvalue())
        self.assertNotIn("hidden", stream.getvalue())
        self.assertNotIn("secret-value", stream.getvalue())
