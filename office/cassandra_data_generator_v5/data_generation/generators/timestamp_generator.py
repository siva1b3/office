import re
from datetime import datetime, timedelta

from .base_generator import TemporalGenerator


class TimestampGenerator(TemporalGenerator):
    def parse(self, value, args):
        fmt = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z"
        if not isinstance(value, str) or not re.fullmatch(fmt, value):
            raise ValueError("use quoted UTC timestamps with Z and optional milliseconds")
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    def build_range(self, low, high):
        span = (high - low) // timedelta(milliseconds=1)
        return span, lambda rng: low + timedelta(milliseconds=rng.randint(0, span))
