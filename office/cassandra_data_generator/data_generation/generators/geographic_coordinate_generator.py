"""Generate coordinate strings on an exact grid of degrees, minutes or seconds."""

from fractions import Fraction
from math import ceil, floor, prod

from ..quota_allocator import RuleValidator, Source
from .text_generator import TextGenerator

AXES = {
    "latitude": (90, "N", "S"),
    "longitude": (180, "E", "W"),
}
UNITS = {"DD": 1, "DDM": 60, "DMS": 3600}


class GeographicCoordinateGenerator(TextGenerator):
    """Reuse the text generator's null and empty quotas and provide a new source."""

    default = "geographic"

    @staticmethod
    def bound(value, limit, field):
        if type(value) not in (int, float) or not -limit <= value <= limit:
            raise ValueError(f"{field} must be a number between {-limit} and {limit}")
        return Fraction(str(value))

    def axis_range(self, axis, args, ticks, direction):
        limit, positive, negative = AXES[axis]
        lo, hi = f"min_{axis}", f"max_{axis}"
        low = self.bound(args.get(lo, -limit), limit, lo)
        high = self.bound(args.get(hi, limit), limit, hi)
        if low > high:
            raise ValueError(f"{lo} cannot exceed {hi}")
        # Round inward so rendering can never take a sample beyond its bounds.
        first, last = ceil(low * ticks), floor(high * ticks)
        if direction == positive:
            first = max(first, 0)
        if direction == negative:
            last = min(last, -1)
        if first > last:
            raise ValueError(f"no {axis} value fits the bounds, direction and precision")
        return first, last

    def literal(self, method, args, size):
        if self.cql_type != "text" or method != self.default:
            raise ValueError("geographic requires a text column and generator: geographic")
        kind = args.get("coordinate_type")
        if kind not in ("latitude", "longitude", "lat_long"):
            raise ValueError("coordinate_type must be latitude, longitude or lat_long")
        axes = tuple(AXES) if kind == "lat_long" else (kind,)
        options = ["format", "direction", "include_symbols", "decimal_places"]
        for axis in axes:
            options.extend((f"min_{axis}", f"max_{axis}"))
        if len(axes) == 2:
            options.append("separator")
        RuleValidator.fields(args, ["coordinate_type"], options)

        self.format = args.get("format", "DD")
        if self.format not in tuple(UNITS):
            raise ValueError("format must be DD, DDM or DMS")
        self.places = RuleValidator.integer(
            args.get("decimal_places", {"DD": 6, "DDM": 3, "DMS": 2}[self.format])
        )
        if not 0 <= self.places <= 9:
            raise ValueError("decimal_places must be between 0 and 9")
        self.scale = 10**self.places
        self.symbols = args.get("include_symbols", True)
        if type(self.symbols) is not bool:
            raise ValueError("include_symbols must be a boolean")
        separator = args.get("separator", ", ")
        if not isinstance(separator, str) or not separator:
            raise ValueError("separator must be a nonempty string")
        self.direction = args.get("direction", "hemisphere")
        allowed = ["signed", "hemisphere"]
        if len(axes) == 1:
            allowed.extend(AXES[kind][1:])
        if self.direction not in allowed:
            raise ValueError(f"direction must be one of {allowed}")

        ticks = UNITS[self.format] * self.scale
        ranges = {axis: self.axis_range(axis, args, ticks, self.direction) for axis in axes}
        capacity = prod(last - first + 1 for first, last in ranges.values())

        def draw(rng):
            return separator.join(
                self.render(axis, rng.randint(first, last))
                for axis, (first, last) in ranges.items()
            )

        return Source(draw, capacity > 1, capacity)

    def render(self, axis, value):
        _, positive, negative = AXES[axis]
        signed = self.direction == "signed"
        prefix = "-" if signed and value < 0 else ""
        suffix = "" if signed else " " + (negative if value < 0 else positive)
        whole, fraction = divmod(abs(value), self.scale)
        decimals = f".{fraction:0{self.places}d}" if self.places else ""
        deg, minute, second = ("°", "′", "″") if self.symbols else ("", "", "")
        if self.format == "DD":
            body = f"{whole}{decimals}{deg}"
        elif self.format == "DDM":
            degrees, minutes = divmod(whole, 60)
            body = f"{degrees}{deg} {minutes:02d}{decimals}{minute}"
        else:
            degrees, remainder = divmod(whole, 3600)
            minutes, seconds = divmod(remainder, 60)
            body = f"{degrees}{deg} {minutes:02d}{minute} {seconds:02d}{decimals}{second}"
        return prefix + body + suffix
