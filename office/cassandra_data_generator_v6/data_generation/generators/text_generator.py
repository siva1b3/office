import re
import string

from ..quota_allocator import QuotaAllocator, RuleValidator, Source
from .base_generator import ColumnGenerator


class TextGenerator(ColumnGenerator):
    alphabets = {
        "alphabetic": string.ascii_letters,
        "numeric": string.digits,
        "alphanumeric": string.ascii_letters + string.digits,
        "alphanumeric_special": string.ascii_letters + string.digits + "!@#$%_-.",
    }

    def __init__(self, cql_type, rule, size):
        self.empty = rule.get("empty_percentage", 0)
        super().__init__(cql_type, {k: v for k, v in rule.items() if k != "empty_percentage"}, size)

    def parse(self, value, args):
        if not isinstance(value, str) or not value:
            raise ValueError("expected nonempty text")
        return value

    def _split(self, nulls):
        missing, empty, populated = QuotaAllocator.allocate(self.size, nulls, self.empty)
        self.add(missing, Source.constant(None))
        self.add(empty, Source.constant(""))
        return populated

    def random(self, args, nulls):
        RuleValidator.fields(args, ["min_length", "max_length"], ["character_set"])
        low, high = (
            RuleValidator.integer(args["min_length"]),
            RuleValidator.integer(args["max_length"]),
        )
        if not 1 <= low <= high <= 1_000_000:
            raise ValueError("require 1 <= min_length <= max_length <= 1000000")
        alphabet = self.alphabets.get(args.get("character_set", "alphanumeric"))
        if alphabet is None:
            raise ValueError("invalid character_set")

        def draw(rng):
            return "".join(rng.choices(alphabet, k=rng.randint(low, high)))

        capacity = sum(len(alphabet) ** n for n in range(low, high + 1)) if high <= 16 else None
        self.add(self._split(nulls), Source(draw, True, capacity))

    def literal(self, method, args, size):
        if method == "sequence":
            RuleValidator.fields(args, ["pattern"], ["start", "step"])
            pattern = args["pattern"]
            if not isinstance(pattern, str) or not re.fullmatch(
                r"[^{}]*\{(?::0[1-9][0-9]{0,2}d)?\}[^{}]*", pattern
            ):
                raise ValueError("use one {} or {:03d} placeholder")
            return Source.sequence(args, size, pattern.format)
        return super().literal(method, args, size)
