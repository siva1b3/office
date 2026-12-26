import io
import json
import logging
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import structlog
from observability.logging_manager import LoggingManager


class LoggingTests(unittest.TestCase):
    def test_json_logging(self):
        stream = io.StringIO()
        root = logging.getLogger()
        old_handlers, old_level = root.handlers[:], root.level
        old_configured = LoggingManager._configured
        try:
            with redirect_stderr(stream):
                LoggingManager.configure(format="json")
                LoggingManager.get_logger("test").info("test_event", count=3)
                logging.getLogger("driver").info("driver_event")
            events = [json.loads(line) for line in stream.getvalue().splitlines()]
            self.assertEqual(events[0]["event"], "test_event")
            self.assertEqual(events[0]["count"], 3)
            self.assertEqual(events[1]["event"], "driver_event")
        finally:
            for handler in root.handlers[:]:
                root.removeHandler(handler)
                handler.close()
            root.handlers = old_handlers
            root.setLevel(old_level)
            structlog.reset_defaults()
            LoggingManager._configured = old_configured

    def test_invalid_format(self):
        with self.assertRaises(ValueError):
            LoggingManager.configure(format="invalid")

    def test_configure_once(self):
        with patch.object(LoggingManager, "_configured", False):
            def mark_configured(**_kwargs):
                LoggingManager._configured = True

            with patch.object(LoggingManager, "configure", side_effect=mark_configured) as configure:
                LoggingManager.configure_once(level="INFO", format="rich")
                LoggingManager.configure_once(level="INFO", format="rich")
                configure.assert_called_once_with(level="INFO", format="rich")
