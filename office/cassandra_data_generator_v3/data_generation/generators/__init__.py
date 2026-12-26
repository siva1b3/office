"""Shared generation primitives. A source creates a value in a chosen category."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import count
from random import Random
from typing import Callable


def fields(rule, required=(), optional=()):
    if not isinstance(rule, dict):
        raise ValueError("expected a mapping")
    missing = set(required) - rule.keys()
    extra = rule.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"missing fields {sorted(missing)}, unsupported fields {sorted(extra)}")


def integer(value):
    if type(value) is not int:
        raise ValueError("expected an integer")
    return value


def percentage(value):
    if type(value) not in (int, float) or not 0 <= value <= 100:
        raise ValueError("percentage must be between 0 and 100")
    return Fraction(str(value))


def allocate(size, *percentages):
    """Largest-remainder allocation with stable ties and a residual category."""
    weights = [percentage(p) for p in percentages]
    remainder = 100 - sum(weights)
    if remainder < 0:
        raise ValueError("combined percentages exceed 100")
    shares = [Fraction(size) * p / 100 for p in [*weights, remainder]]
    counts = [int(x) for x in shares]
    order = sorted(range(len(shares)), key=lambda i: counts[i] - shares[i])
    for i in order[:size - sum(counts)]:
        counts[i] += 1
    return counts


@dataclass(frozen=True)
class Source:
    draw: Callable[[Random], object]
    variable: bool = False
    capacity: int | None = 1


def constant(value):
    return Source(lambda rng: value)


def sequence(rule, size, convert):
    start = integer(rule.get("start", 1))
    step = integer(rule.get("step", 1))
    if not step:
        raise ValueError("sequence step cannot be zero")
    convert(start)
    convert(start + max(0, size - 1) * step)
    numbers = count(start, step)
    return Source(lambda rng: convert(next(numbers)), capacity=size)


class ColumnGenerator:
    default = "random"
    extra_fields = ()

    def __init__(self, cql_type, rule, size):
        self.cql_type = cql_type
        self.size = size
        self.pools = []
        self.remaining = size
        args = rule.copy()
        method = args.pop("generator", self.default)
        nulls = args.pop("null_percentage", 0)
        if method == "random" and self.default == "random":
            self.random(args, nulls)
        else:
            populated = self._split(nulls)
            self.add(populated, self.literal(method, args, populated))

    def _split(self, nulls):
        missing, populated = allocate(self.size, nulls)
        self.add(missing, constant(None))
        return populated

    def add(self, amount, source):
        if amount:
            self.pools.append([amount, source])

    def take(self, rng):
        """Sample without replacement from remaining quotas, in constant space."""
        ticket = rng.randrange(self.remaining) if len(self.pools) > 1 else 0
        for pool in self.pools:
            if ticket < pool[0]:
                pool[0] -= 1
                self.remaining -= 1
                return pool[1]
            ticket -= pool[0]
        raise RuntimeError("Quota exhausted")

    def literal(self, method, args, size):
        if method == "fixed":
            fields(args, ["fixed_value"], self.extra_fields)
            return constant(self.parse(args["fixed_value"], args))
        if method == "choice":
            fields(args, ["values"], self.extra_fields)
            values = args["values"]
            if not isinstance(values, list) or not values:
                raise ValueError("values must be a nonempty list")
            items = [self.parse(v, args) for v in values]
            if len(set(items)) != len(items):
                raise ValueError("choices must be distinct after conversion")
            return Source(lambda rng: rng.choice(items), len(items) > 1, len(items))
        raise ValueError(f"unsupported generator {method!r}")

    def parse(self, value, args):
        raise NotImplementedError

    def random(self, args, nulls):
        raise NotImplementedError


class TemporalGenerator(ColumnGenerator):
    def random(self, args, nulls):
        fields(args, ["min", "max"])
        low, high = (self.parse(args[k], args) for k in ("min", "max"))
        if low > high:
            raise ValueError("min cannot exceed max")
        span, draw = self.build_range(low, high)
        missing, populated = allocate(self.size, nulls)
        self.add(missing, constant(None))
        self.add(populated, Source(draw, span > 0, span + 1))


def interval_source(intervals, exclude_zero, decode):
    """Select uniformly over one or more inclusive integer intervals."""
    pieces = []
    for low, high in intervals:
        if exclude_zero and low <= 0 <= high:
            pieces.extend([(low, -1), (1, high)])
        else:
            pieces.append((low, high))
    pieces = [(a, b) for a, b in pieces if a <= b]
    length = sum(b - a + 1 for a, b in pieces)
    if not length:
        raise ValueError("requested value pool is empty")

    def draw(rng):
        index = rng.randrange(length)
        for a, b in pieces:
            if index <= b - a:
                return decode(a + index)
            index -= b - a + 1
        raise RuntimeError("Invalid interval index")

    return Source(draw, length > 1, length)


class NumericGenerator(ColumnGenerator):
    def parse(self, value, args):
        return self.decode(self.encode(value))

    def random(self, args, nulls):
        fields(args, ["min", "max"], ["zero_percentage", "outliers", *self.extra_fields])
        low, high = (self.encode(args[k]) for k in ("min", "max"))
        if low > high:
            raise ValueError("min cannot exceed max")
        out = args.get("outliers", {})
        if "outliers" in args:
            fields(out, ["min", "max", "percentage"])
            outer_low, outer_high = self.encode(out["min"]), self.encode(out["max"])
            if outer_low > low or outer_high < high:
                raise ValueError("outlier bounds must enclose normal bounds")
        missing, zeros, unusual, normal = allocate(
            self.size, nulls, args.get("zero_percentage", 0), out.get("percentage", 0)
        )
        self.add(missing, constant(None))
        self.add(zeros, constant(self.decode(0)))
        reserve = "zero_percentage" in args
        if unusual:
            ranges = [(outer_low, low - 1), (high + 1, outer_high)]
            self.add(unusual, interval_source(ranges, reserve, self.decode))
        if normal:
            self.add(normal, interval_source([(low, high)], reserve, self.decode))
