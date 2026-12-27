from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from itertools import count
from random import Random


class RuleValidator:
    @staticmethod
    def fields(rule, required=(), optional=()):
        if not isinstance(rule, dict):
            raise ValueError("expected a mapping")
        missing = set(required) - rule.keys()
        extra = rule.keys() - set(required) - set(optional)
        if missing or extra:
            raise ValueError(
                f"missing fields {sorted(missing)}, unsupported fields {sorted(extra)}"
            )

    @staticmethod
    def integer(value):
        if type(value) is not int:
            raise ValueError("expected an integer")
        return value

    @staticmethod
    def percentage(value):
        if type(value) not in (int, float) or not 0 <= value <= 100:
            raise ValueError("percentage must be between 0 and 100")
        return Fraction(str(value))


class QuotaAllocator:
    @staticmethod
    def allocate(size, *percentages):
        """Largest-remainder allocation with stable ties and a residual category."""
        weights = [RuleValidator.percentage(p) for p in percentages]
        remainder = 100 - sum(weights)
        if remainder < 0:
            raise ValueError("combined percentages exceed 100")
        shares = [Fraction(size) * p / 100 for p in [*weights, remainder]]
        counts = [int(x) for x in shares]
        order = sorted(range(len(shares)), key=lambda i: counts[i] - shares[i])
        for i in order[: size - sum(counts)]:
            counts[i] += 1
        return counts


@dataclass(frozen=True)
class Source:
    draw: Callable[[Random], object]
    variable: bool = False
    capacity: int | None = 1

    @staticmethod
    def constant(value):
        return Source(lambda rng: value)

    @staticmethod
    def sequence(rule, size, convert):
        start = RuleValidator.integer(rule.get("start", 1))
        step = RuleValidator.integer(rule.get("step", 1))
        if not step:
            raise ValueError("sequence step cannot be zero")
        convert(start)
        convert(start + max(0, size - 1) * step)
        numbers = count(start, step)
        return Source(lambda rng: convert(next(numbers)), capacity=size)

    @staticmethod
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
