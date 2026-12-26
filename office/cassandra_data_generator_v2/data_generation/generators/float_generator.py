import math
import struct

from .decimal_generator import DecimalGenerator


class FloatGenerator(DecimalGenerator):
    """Generate on a decimal grid, then normalize to CQL binary32."""
    accepted = (int, float)

    def encode(self, value):
        ticks = super().encode(value)
        self.decode(ticks)
        return ticks

    def decode(self, ticks):
        try:
            number = struct.unpack(">f", struct.pack(">f", ticks / self.scale))[0]
        except OverflowError as exc:
            raise ValueError("float32 overflow") from exc
        if not math.isfinite(number) or (ticks and not number):
            raise ValueError("value outside float32 range")
        return number
