import logging
import sys
import threading

import structlog
from rich.console import Console
from rich.logging import RichHandler


class LoggingManager:
    """Configure application and third-party logs in one place."""

    _configured = False
    _lock = threading.Lock()

    @classmethod
    def configure_once(cls, **config):
        with cls._lock:
            if not cls._configured:
                cls.configure(**config)

    @classmethod
    def configure(cls, level="INFO", format="rich"):
        if format not in {"rich", "json"}:
            raise ValueError("Log format must be rich or json")

        shared = [
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
        ]

        if format == "rich":
            handler = RichHandler(
                console=Console(stderr=True),
                show_time=False,
                show_level=False,
                show_path=False,
                markup=False,
            )
            renderer = structlog.dev.ConsoleRenderer(colors=False)
        else:
            handler = logging.StreamHandler(sys.stderr)
            renderer = structlog.processors.JSONRenderer()

        handler.setFormatter(
            structlog.stdlib.ProcessorFormatter(
                foreign_pre_chain=shared,
                processors=[
                    structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                    structlog.processors.format_exc_info,
                    renderer,
                ],
            )
        )

        logging.basicConfig(level=level.upper(), handlers=[handler], force=True)

        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                *shared,
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=False,
        )

        cls._configured = True

    @staticmethod
    def get_logger(name):
        return structlog.get_logger(name)
