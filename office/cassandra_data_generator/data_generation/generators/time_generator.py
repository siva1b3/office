import re
from datetime import time

from .base_generator import TemporalGenerator


class TimeGenerator(TemporalGenerator):
    def parse(self, value, args):
        if not isinstance(value, str) or not re.fullmatch(r"\d{2}:\d{2}:\d{2}", value):
            raise ValueError("use a quoted HH:MM:SS time")
        return time.fromisoformat(value)

    def build_range(self, low, high):
        def seconds(t):
            return t.hour * 3600 + t.minute * 60 + t.second

        first, last = seconds(low), seconds(high)

        def draw(rng):
            n = rng.randint(first, last)
            return time(n // 3600, n // 60 % 60, n % 60)

        return last - first, draw
