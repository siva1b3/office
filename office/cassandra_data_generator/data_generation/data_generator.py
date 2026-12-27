from math import prod
from random import Random

from .batch_generator import BatchGenerator
from .generator_registry import GeneratorRegistry


class DataGenerator:
    """Compile and stream data from plain CQL types and YAML column rules."""

    def __init__(self, types, rules, keys, count, rng=None):
        self.types = types
        self.rules = rules
        self.keys = tuple(keys)
        self.rng = rng or Random()
        self.registry = GeneratorRegistry()
        self.count = count
        self._columns = self._compile(count)
        self.key_capacity = self._capacity()

    def _compile(self, count):
        if type(count) is not int or count < 0:
            raise ValueError("Expected a nonnegative record count")
        columns = {}
        for name, rule in self.rules.items():
            try:
                if not isinstance(rule, dict) or name not in self.types:
                    raise ValueError("Missing type or invalid rule")
                columns[name] = self.registry.build(self.types[name], rule, max(1, count))
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(f"{name}: {exc}") from exc
        return columns

    def _capacity(self):
        return prod(
            sum(source.capacity or self.count for _, source in self._columns[k].pools)
            for k in self.keys
            if k in self._columns
        )

    def generate_batches(self, batch_size, groups=None):
        """Each group supplies (inherited values, count). Reallocate quotas to the actual total."""
        if groups is None:
            groups = [({}, self.count)]
        groups = list(groups)
        if any(type(n) is not int or n < 0 for _, n in groups):
            raise ValueError("Invalid group size")
        count = sum(n for _, n in groups)
        if count > self.count:
            raise ValueError("Group count exceeds preflight limit")
        columns = (
            self._columns
            if count == self.count and self._columns is not None
            else self._compile(count)
        )
        self._columns = None
        yield from BatchGenerator(columns, self.keys, self.rng).batches(batch_size, groups)
