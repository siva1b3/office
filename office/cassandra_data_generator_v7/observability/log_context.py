from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class LogContext:
    """A clock shared by all terminal messages for one invocation."""

    def __init__(self, timezone=None):
        try:
            self.zone = ZoneInfo(timezone) if timezone else None
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unknown logging timezone {timezone!r}") from exc

    def now(self):
        return datetime.now(self.zone).strftime("%H:%M:%S")
