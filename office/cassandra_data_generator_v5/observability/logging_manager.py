import logging
import sys

import structlog

from .log_context import LogContext
from .log_formatter import LogFormatter
from .log_sanitizer import LogSanitizer


class DriverHandler(logging.Handler):
    """Report driver warnings without rendering queries, parameters or exception text."""

    def __init__(self, log):
        super().__init__(logging.WARNING)
        self.log = log

    def emit(self, record):
        self.log.log(
            record.levelno,
            "driver_message",
            source=record.name,
            origin=f"{record.funcName}:{record.lineno}",
            error_type=record.exc_info[0].__name__
            if record.exc_info and record.exc_info[0]
            else None,
        )


class LoggingManager:
    """Own an isolated application logger and a temporary Cassandra log handler."""

    def __init__(self, config, context=None, stream=None):
        self.context = context or LogContext()
        self.stream = stream or sys.stderr
        self.sanitizer = LogSanitizer()
        self._logger = logging.Logger("generator")
        self._logger.propagate = False
        self._driver = logging.getLogger("cassandra")
        self._driver_handler = None
        self._configure(config.get("level", "INFO"), config.get("format", "rich"))

    def _configure(self, level, fmt):
        if not isinstance(level, str) or level.upper() not in (
            "DEBUG",
            "INFO",
            "WARNING",
            "ERROR",
            "CRITICAL",
        ):
            raise ValueError("Invalid logging.level")
        self._logger.setLevel(level.upper())
        handler, self._processors = LogFormatter.build(fmt, self.stream, self.sanitizer)
        self._logger.addHandler(handler)

    def failure(self, exc, include_reason=False):
        return self.sanitizer.clean(self.sanitizer.failure(exc, include_reason))

    def get_logger(self, component):
        return structlog.stdlib.BoundLogger(
            self._logger, self._processors, self.context.fields(component)
        )

    def __enter__(self):
        if self._driver_handler is None:
            self._driver_handler = DriverHandler(self.get_logger("driver"))
            self._driver.addHandler(self._driver_handler)
        return self

    def __exit__(self, *args):
        if self._driver_handler is not None:
            self._driver.removeHandler(self._driver_handler)
            self._driver_handler.close()
            self._driver_handler = None
        for handler in self._logger.handlers[:]:
            self._logger.removeHandler(handler)
            handler.close()
