import logging

import structlog
from rich.console import Console
from rich.logging import RichHandler


class LogFormatter:
    @staticmethod
    def build(fmt, stream, sanitizer):
        if fmt == "rich":
            handler = RichHandler(
                console=Console(file=stream),
                show_time=False,
                show_level=False,
                show_path=False,
                markup=False,
            )
            renderer = structlog.dev.ConsoleRenderer(colors=False)
        elif fmt == "json":
            handler = logging.StreamHandler(stream)
            renderer = structlog.processors.JSONRenderer(ensure_ascii=False)
        else:
            raise ValueError("logging.format must be rich or json")

        return handler, [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            sanitizer,
            renderer,
        ]
