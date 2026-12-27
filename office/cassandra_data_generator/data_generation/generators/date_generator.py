import re
from datetime import date, timedelta

from .base_generator import TemporalGenerator


class DateGenerator(TemporalGenerator):
    def parse(self, value, args):
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("use a quoted YYYY-MM-DD date")
        return date.fromisoformat(value)

    def build_range(self, low, high):
        span = (high - low).days
        return span, lambda rng: low + timedelta(days=rng.randint(0, span))
